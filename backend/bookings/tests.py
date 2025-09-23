from django.test import TestCase
from django.utils import timezone
from datetime import datetime, time as t, timedelta, date
from .models import RestaurantConfig, SlotCapacity, Bookings
from .forms import BookingForm


class PerSlotSeatCapacityTests(TestCase):
    def setUp(self):
        # Keep validation simple: open 17:00-20:00, no lead time for tests
        RestaurantConfig.objects.create(open_time=t(17,0), close_time=t(20,0), lead_time_minutes=0, max_daily_bookings=100)
        # Wednesday (2): 4 seats at 17:00; Friday (4): 5 seats at 17:00
        SlotCapacity.objects.create(day_of_week=2, time_of_day=t(17,0), max_bookings=4)
        SlotCapacity.objects.create(day_of_week=4, time_of_day=t(17,0), max_bookings=5)

    def aware(self, y, m, d, hh, mm):
        return timezone.make_aware(datetime(y, m, d, hh, mm))

    def next_weekday_date(self, target_weekday):
        """Return a date >= tomorrow that matches target_weekday (Mon=0..Sun=6)."""
        today = timezone.localdate()
        # ensure future by starting from tomorrow
        start = today + timedelta(days=1)
        days_ahead = (target_weekday - start.weekday()) % 7
        return start + timedelta(days=days_ahead)

    def test_wednesday_blocks_when_seat_sum_exceeds_capacity(self):
        # Choose the next upcoming Wednesday at 17:00 in the future
        wednesday = self.next_weekday_date(2)
        dt = self.aware(wednesday.year, wednesday.month, wednesday.day, 17, 0)

        # First booking for 3 seats
        f1 = BookingForm(data={
            'name': 'A', 'email': 'a@x.com', 'phone_number': '1',
            'party_size': 3,
            'booking_datetime': dt.isoformat(), 'status': 'pending'
        })
        self.assertTrue(f1.is_valid(), f1.errors)
        f1.save()

        # Second booking requesting 2 seats should exceed 4-seat cap → invalid
        f2 = BookingForm(data={
            'name': 'B', 'email': 'b@x.com', 'phone_number': '2',
            'party_size': 2,
            'booking_datetime': dt.isoformat(), 'status': 'pending'
        })
        self.assertFalse(f2.is_valid())

    def test_friday_allows_multiple_until_capacity(self):
        # Choose the next upcoming Friday at 17:00 in the future
        friday = self.next_weekday_date(4)
        dt = self.aware(friday.year, friday.month, friday.day, 17, 0)

        # Fill 5-seat cap with 2 + 2 + 1
        f1 = BookingForm(data={'name': 'A', 'email': 'a@x.com', 'phone_number': '1', 'party_size': 2, 'booking_datetime': dt.isoformat(), 'status': 'pending'})
        f2 = BookingForm(data={'name': 'B', 'email': 'b@x.com', 'phone_number': '2', 'party_size': 2, 'booking_datetime': dt.isoformat(), 'status': 'pending'})
        f3 = BookingForm(data={'name': 'C', 'email': 'c@x.com', 'phone_number': '3', 'party_size': 1, 'booking_datetime': dt.isoformat(), 'status': 'pending'})
        self.assertTrue(f1.is_valid(), f1.errors); f1.save()
        self.assertTrue(f2.is_valid(), f2.errors); f2.save()
        self.assertTrue(f3.is_valid(), f3.errors); f3.save()

        # One more seat would exceed capacity → invalid
        f4 = BookingForm(data={'name': 'D', 'email': 'd@x.com', 'phone_number': '4', 'party_size': 1, 'booking_datetime': dt.isoformat(), 'status': 'pending'})
        self.assertFalse(f4.is_valid())
