# backend/bookings/views.py
"""
Views for the capacity-per-timeslot booking app.

University-level goals:
- Keep each view small and single-purpose.
- Add short docstrings explaining *what* the view does.
- Use clear variable names and comments so another student can follow along.
"""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, redirect
from django.contrib import messages  # optional: only needed if you want flash messages

from .forms import BookingForm
from .models import Bookings


from .forms import RestaurantConfigForm
from .models import RestaurantConfig


from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.urls import reverse
from django.conf import settings

def register(request: HttpRequest) -> HttpResponse:
    """
    Simple user registration using Django's built-in UserCreationForm.
    On success, logs the user in and redirects to home.
    """
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {"form": form})



def admin_entry(request: HttpRequest) -> HttpResponse:
    """
    Small entry page for staff: choose to log in or book as a guest.
    University note: This is a simple navigation helper, not access control.
    """
    return render(request, 'admin_entry.html')


def user_login(request: HttpRequest) -> HttpResponse:
    """
    Custom login view with better UX than Django's default.
    Redirects to user dashboard or admin based on user type.
    """
    if request.user.is_authenticated:
        return redirect('user_dashboard')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            # Redirect based on user type (staff vs regular user)
            if user.is_staff:
                return redirect('admin:index')  # Django admin
            else:
                return redirect('user_dashboard')
    else:
        form = AuthenticationForm()
    
    return render(request, 'login.html', {'form': form})


@login_required
def user_dashboard(request: HttpRequest) -> HttpResponse:
    """
    User dashboard showing their bookings and quick actions.
    Only accessible to logged-in users.
    """
    # Get user's bookings (if they have any associated with their email)
    user_bookings = Bookings.objects.filter(email=request.user.email).order_by('-booking_datetime')
    
    # Get upcoming bookings (next 30 days)
    from datetime import timedelta
    upcoming = user_bookings.filter(
        booking_datetime__gte=timezone.now(),
        booking_datetime__lte=timezone.now() + timedelta(days=30),
        status='confirmed'
    )[:5]
    
    # Get past bookings for history
    past_bookings = user_bookings.filter(
        booking_datetime__lt=timezone.now()
    )[:5]
    
    context = {
        'upcoming_bookings': upcoming,
        'past_bookings': past_bookings,
        'total_bookings': user_bookings.count(),
    }
    return render(request, 'user_dashboard.html', context)


def user_logout(request: HttpRequest) -> HttpResponse:
    """
    Logout view that redirects to home page.
    """
    auth_logout(request)
    return redirect('home')


def home(request: HttpRequest) -> HttpResponse:
    """
    Render a simple homepage with a CTA (link/button) to create a booking.

    Template expected:
        templates/index.html
    """
    # Show last 5 recent bookings for social proof (names partially masked)
    recent = Bookings.objects.order_by('-booking_datetime')[:5]
    return render(request, 'index.html', {"recent": recent})


def create_booking(request: HttpRequest) -> HttpResponse:
    """
    Display the booking form (GET) and handle form submission (POST).

    Flow:
      - GET  -> show an empty BookingForm
      - POST -> bind data to BookingForm, validate using form.clean()
             -> if valid: save booking and redirect to success page
             -> if invalid: re-render the page with inline error messages

    Template expected:
        templates/booking_form.html
      The template should render {{ form }} fields and show {{ form.errors }}.
    """
    # Optional prefill from availability select (?datetime=ISO)
    initial = {}
    prefill_iso = request.GET.get('datetime')
    if prefill_iso:
        initial['booking_datetime'] = prefill_iso

    # Build slot grid for a chosen date
    try:
        date_str = request.GET.get('date')
        target_date = d_mod.fromisoformat(date_str) if date_str else timezone.localdate()
    except ValueError:
        target_date = timezone.localdate()

    weekday_index = target_date.weekday()
    slots_for_day = SlotCapacity.objects.filter(day_of_week=weekday_index).order_by('time_of_day')
    slot_rows = []
    for slot in slots_for_day:
        existing = Bookings.objects.filter(
            booking_datetime__date=target_date,
            booking_datetime__time=slot.time_of_day,
        ).aggregate(total=Sum('party_size'))['total'] or 0
        remaining = max(slot.max_bookings - existing, 0)
        slot_dt = timezone.make_aware(dt_mod.combine(target_date, slot.time_of_day)) if timezone.is_naive(dt_mod.combine(target_date, slot.time_of_day)) else dt_mod.combine(target_date, slot.time_of_day)
        slot_rows.append({'time': slot.time_of_day, 'remaining': remaining, 'max': slot.max_bookings, 'prefill_iso': slot_dt.isoformat()})

    if request.method == "POST":
        # Honeypot field to deter bots
        if request.POST.get('website'):
            return redirect('booking_success')

        # Simple rate limiting: 1 submit per 5 seconds per session
        now_ts = timezone.now().timestamp()
        last = request.session.get('last_booking_attempt')
        if last and now_ts - last < 5:
            messages.error(request, "Please wait a few seconds before submitting again.")
            form = BookingForm(request.POST)
            return render(request, 'booking_form.html', {"form": form})

        form = BookingForm(request.POST)           # bind POST data to form
        if form.is_valid():                        # run field + business-rule validation
            booking = form.save()                  # create the booking
            request.session['last_booking_attempt'] = now_ts

            # Send confirmation email with manage + cancel links
            if booking.email and getattr(settings, 'EMAIL_ENABLED', False):
                manage_url = request.build_absolute_uri(reverse('manage_booking', args=[str(booking.manage_token)]))
                cancel_url = request.build_absolute_uri(reverse('cancel_booking', args=[str(booking.manage_token)]))
                subject = 'Your booking confirmation'
                body = (
                    f"Hi {booking.name},\n\n"
                    f"We received your booking for {booking.booking_datetime}.\n"
                    f"Party size: {booking.party_size}.\n\n"
                    f"Manage your booking: {manage_url}\n"
                    f"Cancel your booking: {cancel_url}\n\n"
                    f"Thanks!"
                )
                try:
                    send_mail(subject, body, None, [booking.email], fail_silently=True)
                except Exception:
                    pass
            # Optional UX improvement: show a one-off success message
            # messages.success(request, "Booking created successfully.")
            return redirect('booking_success')     # always redirect after POST
    else:
        form = BookingForm(initial=initial)        # empty or prefilled for GET

    context = {"form": form, 'slot_rows': slot_rows, 'target_date': target_date}
    return render(request, 'booking_form.html', context)


def booking_success(request: HttpRequest) -> HttpResponse:
    """
    Confirmation page shown after a successful booking.

    Template expected:
        templates/booking_success.html
    """
    return render(request, 'booking_success.html')


def bookings_list(request: HttpRequest) -> HttpResponse:
    """
    Owner-facing list of bookings, ordered by date/time (soonest first).

    Why:
      - Gives a small business a quick way to see the day/week at a glance.
      - Simple read-only view keeps the project 'basic' but useful.

    Template expected:
        templates/bookings_list.html
      The template should loop over {{ bookings }} and print key fields.
    """
    bookings = Bookings.objects.order_by('booking_datetime')
    context = {"bookings": bookings}
    return render(request, 'bookings_list.html', context)


from django import forms as djforms

def manage_booking(request: HttpRequest, token: str) -> HttpResponse:
    """
    Allow customers to edit non-time fields via a secure token.
    """
    try:
        booking = Bookings.objects.get(manage_token=token)
    except Bookings.DoesNotExist:
        return redirect('home')

    class ManageForm(djforms.ModelForm):
        class Meta:
            model = Bookings
            fields = ['name','email','phone_number','party_size']

    if request.method == 'POST':
        form = ManageForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            return redirect('manage_booking', token=token)
    else:
        form = ManageForm(instance=booking)

    return render(request, 'manage_booking.html', {'form': form, 'booking': booking})


def cancel_booking(request: HttpRequest, token: str) -> HttpResponse:
    try:
        booking = Bookings.objects.get(manage_token=token)
    except Bookings.DoesNotExist:
        return redirect('home')
    booking.status = 'cancelled'
    booking.save()
    # Try to promote waitlist after a cancellation
    _try_promote_waitlist(booking.booking_datetime)
    return render(request, 'booking_cancelled.html', {'booking': booking})


def staff_dashboard(request: HttpRequest) -> HttpResponse:
    """
    Simple staffing recommendations based on total seats in each slot.
    Heuristic (uni-level):
      - base: 1 barman, 1 waiter, 1 runner
      - +1 waiter per 10 seats, +1 runner per 15 seats, +1 barman per 20 seats
    Shows today and tomorrow.
    """
    today = timezone.localdate()
    days = [today, today + timedelta(days=1)]

    recs = []
    for day in days:
        day_rows = []
        weekday_index = day.weekday()
        slots = SlotCapacity.objects.filter(day_of_week=weekday_index).order_by('time_of_day')
        for slot in slots:
            seats = Bookings.objects.filter(
                booking_datetime__date=day,
                booking_datetime__time=slot.time_of_day,
            ).aggregate(total=Sum('party_size'))['total'] or 0
            # Use configured requirements if present, else heuristic fallback
            req = StaffRequirement.objects.filter(day_of_week=weekday_index, time_of_day=slot.time_of_day).first()
            if req:
                barmen, waiters, runners = req.barmen, req.waiters, req.runners
            else:
                barmen = 1 + (seats // 20)
                waiters = 1 + (seats // 10)
                runners = 1 + (seats // 15)
            day_rows.append({
                'time': slot.time_of_day,
                'seats': seats,
                'barmen': barmen,
                'waiters': waiters,
                'runners': runners,
                'understaffed': seats > (waiters * 10),
            })
        recs.append({'date': day, 'rows': day_rows})

    return render(request, 'staff_dashboard.html', {'days': recs})


from datetime import datetime as dt_mod, date as d_mod, time as t_mod, timedelta
from django.utils import timezone
from django.db.models import Sum
from .models import SlotCapacity
from .models import WaitlistEntry, StaffRequirement

def availability(request: HttpRequest) -> HttpResponse:
    """
    Show remaining seats per time slot for a chosen date.
    - Defaults to today if no date provided.
    - Lists only slots defined in SlotCapacity for that weekday.
    """
    # Parse ?date=YYYY-MM-DD
    try:
        date_str = request.GET.get('date')
        target_date = d_mod.fromisoformat(date_str) if date_str else timezone.localdate()
    except ValueError:
        target_date = timezone.localdate()

    weekday_index = target_date.weekday()
    slots = SlotCapacity.objects.filter(day_of_week=weekday_index).order_by('time_of_day')

    # Compute remaining seats per slot
    slot_rows = []
    for slot in slots:
        # sum party_size for existing bookings at this date+time
        existing = Bookings.objects.filter(
            booking_datetime__date=target_date,
            booking_datetime__time=slot.time_of_day,
        ).aggregate(total=Sum('party_size'))['total'] or 0
        remaining = max(slot.max_bookings - existing, 0)

        # build ?datetime param for prefill
        slot_dt = timezone.make_aware(dt_mod.combine(target_date, slot.time_of_day)) if timezone.is_naive(dt_mod.combine(target_date, slot.time_of_day)) else dt_mod.combine(target_date, slot.time_of_day)
        slot_rows.append({
            'time': slot.time_of_day,
            'remaining': remaining,
            'max': slot.max_bookings,
            'prefill_iso': slot_dt.isoformat(),
        })

    # Build a simple 14-day mini calendar with total remaining seats per day
    days = []
    for i in range(7):
        day = timezone.localdate() + timedelta(days=i)
        w = day.weekday()
        day_slots = SlotCapacity.objects.filter(day_of_week=w)
        total_remaining = 0
        for s in day_slots:
            taken = Bookings.objects.filter(booking_datetime__date=day, booking_datetime__time=s.time_of_day).aggregate(total=Sum('party_size'))['total'] or 0
            total_remaining += max(s.max_bookings - taken, 0)
        days.append({'date': day, 'remaining': total_remaining, 'selected': day == target_date})

    context = {
        'target_date': target_date,
        'slots': slot_rows,
        'days': days,
    }
    return render(request, 'availability.html', context)


def join_waitlist(request: HttpRequest) -> HttpResponse:
    """POST endpoint to join the waitlist for a full slot."""
    if request.method != 'POST':
        return redirect('availability')
    name = request.POST.get('name') or 'Guest'
    email = request.POST.get('email')
    phone = request.POST.get('phone_number') or 'N/A'
    party = int(request.POST.get('party_size') or 2)
    dt_iso = request.POST.get('desired_datetime')
    try:
        desired = timezone.make_aware(dt_mod.fromisoformat(dt_iso)) if 'T' in dt_iso else dt_mod.fromisoformat(dt_iso)
    except Exception:
        return redirect('availability')
    WaitlistEntry.objects.create(name=name, email=email, phone_number=phone, party_size=party, desired_datetime=desired)
    return redirect('availability')


def _try_promote_waitlist(desired_dt):
    """If seats became available due to cancellation, promote earliest waitlist entries.
    Simple approach: try to create a booking for the first entry that fits.
    """
    slot_time = desired_dt.time().replace(second=0, microsecond=0)
    weekday = desired_dt.weekday()
    cap_row = SlotCapacity.objects.filter(day_of_week=weekday, time_of_day=slot_time).first()
    if not cap_row:
        return
    taken = Bookings.objects.filter(booking_datetime__date=desired_dt.date(), booking_datetime__time=slot_time).aggregate(total=Sum('party_size'))['total'] or 0
    available = max(cap_row.max_bookings - taken, 0)
    if available <= 0:
        return
    entries = WaitlistEntry.objects.filter(desired_datetime=desired_dt, promoted=False).order_by('created_at')
    for entry in entries:
        if entry.party_size <= available:
            Bookings.objects.create(
                name=entry.name,
                email=entry.email,
                phone_number=entry.phone_number,
                party_size=entry.party_size,
                booking_datetime=desired_dt,
                status='pending',
            )
            entry.promoted = True
            entry.save(update_fields=['promoted'])
            available -= entry.party_size
        if available <= 0:
            break
