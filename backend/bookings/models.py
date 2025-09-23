# backend/bookings/models.py
from django.db import models
from django.utils import timezone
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


# Loyalty Program Models
class LoyaltyTier(models.Model):
    """Customer loyalty tiers with different benefits."""
    TIER_CHOICES = [
        ('bronze', 'Bronze'),
        ('silver', 'Silver'),
        ('gold', 'Gold'),
        ('platinum', 'Platinum'),
    ]
    
    name = models.CharField(max_length=20, choices=TIER_CHOICES, unique=True)
    min_points = models.PositiveIntegerField(default=0)
    max_points = models.PositiveIntegerField(null=True, blank=True)
    discount_percentage = models.PositiveIntegerField(default=0, help_text="Discount percentage for this tier")
    priority_booking = models.BooleanField(default=False, help_text="Priority booking access")
    free_dessert = models.BooleanField(default=False, help_text="Free dessert with booking")
    birthday_reward = models.PositiveIntegerField(default=0, help_text="Bonus points on birthday")
    color = models.CharField(max_length=7, default="#CD7F32", help_text="Hex color for tier display")
    
    class Meta:
        ordering = ['min_points']
    
    def __str__(self):
        return f"{self.get_name_display()} Tier ({self.min_points}+ points)"


class Customer(models.Model):
    """Customer profile for loyalty program."""
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone_number = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    total_points = models.PositiveIntegerField(default=0)
    lifetime_points = models.PositiveIntegerField(default=0)
    tier = models.ForeignKey(LoyaltyTier, on_delete=models.SET_NULL, null=True, blank=True)
    join_date = models.DateTimeField(auto_now_add=True)
    last_visit = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-total_points', 'last_name']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.email})"
    
    def update_tier(self):
        """Update customer tier based on total points."""
        if self.total_points >= 1000:
            tier_name = 'platinum'
        elif self.total_points >= 500:
            tier_name = 'gold'
        elif self.total_points >= 200:
            tier_name = 'silver'
        else:
            tier_name = 'bronze'
        
        try:
            new_tier = LoyaltyTier.objects.get(name=tier_name)
            if self.tier != new_tier:
                self.tier = new_tier
                self.save()
        except LoyaltyTier.DoesNotExist:
            pass
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"


class PointsTransaction(models.Model):
    """Track all points earned and redeemed."""
    TRANSACTION_TYPES = [
        ('earned', 'Points Earned'),
        ('redeemed', 'Points Redeemed'),
        ('bonus', 'Bonus Points'),
        ('expired', 'Points Expired'),
    ]
    
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    points = models.IntegerField()  # Can be negative for redemptions
    description = models.CharField(max_length=200)
    booking = models.ForeignKey(Bookings, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.customer.get_full_name()} - {self.get_transaction_type_display()}: {self.points} points"


class Reward(models.Model):
    """Available rewards that customers can redeem."""
    name = models.CharField(max_length=100)
    description = models.TextField()
    points_cost = models.PositiveIntegerField()
    discount_percentage = models.PositiveIntegerField(default=0, help_text="Percentage discount")
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Fixed discount amount")
    is_active = models.BooleanField(default=True)
    valid_from = models.DateTimeField(auto_now_add=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    max_redemptions = models.PositiveIntegerField(null=True, blank=True, help_text="Max times this reward can be redeemed")
    current_redemptions = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['points_cost']
    
    def __str__(self):
        return f"{self.name} ({self.points_cost} points)"
    
    def is_available(self):
        """Check if reward is still available for redemption."""
        if not self.is_active:
            return False
        if self.valid_until and self.valid_until < timezone.now():
            return False
        if self.max_redemptions and self.current_redemptions >= self.max_redemptions:
            return False
        return True


class RewardRedemption(models.Model):
    """Track when customers redeem rewards."""
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='redemptions')
    reward = models.ForeignKey(Reward, on_delete=models.CASCADE)
    booking = models.ForeignKey(Bookings, on_delete=models.SET_NULL, null=True, blank=True)
    points_used = models.PositiveIntegerField()
    discount_applied = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    redeemed_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-redeemed_at']
    
    def __str__(self):
        return f"{self.customer.get_full_name()} redeemed {self.reward.name}"
