# backend/bookings/models.py
from django.db import models
from datetime import time as t
import uuid


DAYS = [
    (0, 'Monday'), (1, 'Tuesday'), (2, 'Wednesday'),
    (3, 'Thursday'), (4, 'Friday'), (5, 'Saturday'), (6, 'Sunday'),
]

class RestaurantConfig(models.Model):
    """Simple per-restaurant configuration (basic)."""
    open_time = models.TimeField(default=t(10, 0))      # e.g., 10:00 AM
    close_time = models.TimeField(default=t(22, 0))     # e.g., 10:00 PM (exclusive)
    lead_time_minutes = models.PositiveIntegerField(default=30)
    max_daily_bookings = models.PositiveIntegerField(default=50)

    def __str__(self):
        return f"Restaurant Config {self.open_time}-{self.close_time}"


class Bookings(models.Model):
    """Capacity-by-day (no tables), minimal contact + datetime."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ]


    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True) 
    phone_number = models.CharField(max_length=50, default="N/A")
    party_size = models.PositiveIntegerField(default=2)
    booking_datetime = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    manage_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)

    class Meta:
        ordering = ['booking_datetime']

    def __str__(self):
        return f"{self.name} @ {self.booking_datetime} ({self.status})"

class SlotCapacity(models.Model):
    """Max bookings per time-of-day slot for a given weekday (0=Mon … 6=Sun)."""
    day_of_week  = models.PositiveSmallIntegerField(choices=DAYS)
    time_of_day  = models.TimeField(help_text="e.g. 17:00")
    max_bookings = models.PositiveIntegerField(default=30)

    class Meta:
        unique_together = ('day_of_week', 'time_of_day')
        ordering = ('day_of_week', 'time_of_day')

    def __str__(self):
        return f"{self.get_day_of_week_display()} {self.time_of_day} → {self.max_bookings}"


class BlackoutDate(models.Model):
    """Dates when bookings are not allowed (holidays, private events)."""
    date = models.DateField(unique=True)
    reason = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.date} ({self.reason or 'blackout'})"


class PacingCap(models.Model):
    """Max total seats allowed per 15-minute interval for a given weekday.
    quarter_start_time should be a time aligned to 00, 15, 30, 45 minutes.
    """
    day_of_week  = models.PositiveSmallIntegerField(choices=DAYS)
    quarter_start_time = models.TimeField()
    max_seats_15min = models.PositiveIntegerField(default=20)

    class Meta:
        unique_together = ('day_of_week', 'quarter_start_time')
        ordering = ('day_of_week', 'quarter_start_time')

    def __str__(self):
        return f"{self.get_day_of_week_display()} {self.quarter_start_time} → {self.max_seats_15min} seats"


class StaffRequirement(models.Model):
    """Configured staff counts per slot for a given weekday/time."""
    day_of_week = models.PositiveSmallIntegerField(choices=DAYS)
    time_of_day = models.TimeField()
    barmen = models.PositiveIntegerField(default=1)
    waiters = models.PositiveIntegerField(default=1)
    runners = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('day_of_week', 'time_of_day')
        ordering = ('day_of_week', 'time_of_day')

    def __str__(self):
        return f"{self.get_day_of_week_display()} {self.time_of_day}"


class WaitlistEntry(models.Model):
    """Customers waiting for a specific slot when it's full."""
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    phone_number = models.CharField(max_length=50, default="N/A")
    party_size = models.PositiveIntegerField(default=2)
    desired_datetime = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    promoted = models.BooleanField(default=False)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return f"Waitlist {self.name} @ {self.desired_datetime} ({self.party_size})"
