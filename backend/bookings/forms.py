from django import forms
from django.utils import timezone
from datetime import timedelta
from .models import Bookings, RestaurantConfig
from .models import BlackoutDate, PacingCap
from .models import SlotCapacity
from django.db.models import Sum

class RestaurantConfigForm(forms.ModelForm):
    """Owner-facing form to edit basic restaurant settings."""
    class Meta:
        model = RestaurantConfig
        fields = ['open_time', 'close_time', 'lead_time_minutes', 'max_daily_bookings']
        widgets = {
            'open_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'close_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'lead_time_minutes': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'max_daily_bookings': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }

class BookingForm(forms.ModelForm):
    """Validate bookings against restaurant config (open hours, lead time, daily cap)."""

    class Meta:
        model = Bookings
        fields = ['name','email','phone_number','party_size','booking_datetime','status']
        widgets = {
            'name': forms.TextInput(attrs={'class':'form-control'}),
            'email': forms.EmailInput(attrs={'class':'form-control'}),
            'phone_number': forms.TextInput(attrs={'class':'form-control'}),
            'party_size': forms.NumberInput(attrs={'class':'form-control','min': 1}),
            'booking_datetime': forms.DateTimeInput(attrs={'type':'datetime-local','class':'form-control'}),
            'status': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Default all new submissions to pending; field is hidden from users
        if 'status' in self.fields:
            self.fields['status'].initial = 'pending'

    def clean(self):
        cleaned = super().clean()
        dt = cleaned.get('booking_datetime')
        if not dt:
            return cleaned

        config = RestaurantConfig.objects.first()
        if not config:
            # fallback defaults (for fresh DB without config yet)
            from datetime import time as t
            class Dummy: pass
            config = Dummy()
            config.open_time = t(10,0)
            config.close_time = t(22,0)
            config.lead_time_minutes = 30
            config.max_daily_bookings = 50

        local_dt = timezone.localtime(dt) if timezone.is_aware(dt) else dt

        # Rule 1: must book at least lead_time ahead
        if local_dt < timezone.localtime(timezone.now()) + timedelta(minutes=config.lead_time_minutes):
            self.add_error('booking_datetime', f'Must be at least {config.lead_time_minutes} minutes in advance.')

        # Rule 2: booking must be within open/close hours
        if not (config.open_time <= local_dt.time() < config.close_time):
            self.add_error('booking_datetime', f'Outside opening hours ({config.open_time}–{config.close_time}).')

        # Rule 3: daily capacity check (count of bookings)
        count_today = Bookings.objects.filter(
            booking_datetime__date=local_dt.date()
        ).exclude(pk=self.instance.pk if self.instance and self.instance.pk else None).count()
        if count_today >= config.max_daily_bookings:
            self.add_error('booking_datetime', f"Daily limit reached ({config.max_daily_bookings} bookings).")

        # Rule 4: per-timeslot capacity by seats using SlotCapacity
        # We match the exact time component as the slot key (e.g., 17:00)
        slot_time = local_dt.time().replace(second=0, microsecond=0)
        weekday_index = local_dt.weekday()

        capacity_row = SlotCapacity.objects.filter(day_of_week=weekday_index, time_of_day=slot_time).first()
        if capacity_row:
            existing_seats = Bookings.objects.filter(
                booking_datetime__date=local_dt.date(),
                booking_datetime__time=slot_time,
            ).exclude(
                pk=self.instance.pk if self.instance and self.instance.pk else None
            ).aggregate(total=Sum('party_size'))['total'] or 0

            requested_seats = cleaned.get('party_size') or 0
            if requested_seats <= 0:
                self.add_error('party_size', 'Party size must be at least 1.')
            elif existing_seats + requested_seats > capacity_row.max_bookings:
                remaining = max(capacity_row.max_bookings - existing_seats, 0)
                self.add_error('party_size', f"Only {remaining} seats left for this time slot.")

        # Rule 5: Blackout dates
        if BlackoutDate.objects.filter(date=local_dt.date()).exists():
            self.add_error('booking_datetime', 'This date is unavailable (blackout).')

        # Rule 6: Pacing control per 15-minute interval
        quarter = local_dt.replace(minute=(local_dt.minute // 15) * 15, second=0, microsecond=0)
        quarter_time = quarter.time()
        cap = PacingCap.objects.filter(day_of_week=local_dt.weekday(), quarter_start_time=quarter_time).first()
        if cap:
            taken = Bookings.objects.filter(
                booking_datetime__date=local_dt.date(),
                booking_datetime__hour=quarter.hour,
                booking_datetime__minute__gte=quarter.minute,
                booking_datetime__minute__lt=quarter.minute + 15,
            ).exclude(
                pk=self.instance.pk if self.instance and self.instance.pk else None
            ).aggregate(total=Sum('party_size'))['total'] or 0
            requested_seats = cleaned.get('party_size') or 0
            if taken + requested_seats > cap.max_seats_15min:
                remaining_seats = max(cap.max_seats_15min - taken, 0)
                self.add_error('party_size', f"Pacing limit reached for this interval. Only {remaining_seats} seats left.")

        # Ensure status defaults to pending
        if not cleaned.get('status'):
            cleaned['status'] = 'pending'

        return cleaned
