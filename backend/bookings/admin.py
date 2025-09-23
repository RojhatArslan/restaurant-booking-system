from django.contrib import admin
from .models import RestaurantConfig, Bookings
from .models import SlotCapacity, BlackoutDate, PacingCap, StaffRequirement, WaitlistEntry
from .models import LoyaltyTier, Customer, PointsTransaction, Reward, RewardRedemption

@admin.register(RestaurantConfig)
class RestaurantConfigAdmin(admin.ModelAdmin):
    list_display = ('open_time','close_time','lead_time_minutes','max_daily_bookings')

@admin.register(Bookings)
class BookingsAdmin(admin.ModelAdmin):
    list_display = ('booking_datetime','name','email','status')
    list_filter = ('status',)
    search_fields = ('name','email','phone_number')
    date_hierarchy = 'booking_datetime'

@admin.register(SlotCapacity)
class SlotCapacityAdmin(admin.ModelAdmin):
    list_display = ('day_of_week','time_of_day','max_bookings')
    list_filter = ('day_of_week',)
    ordering = ('day_of_week','time_of_day')

@admin.register(BlackoutDate)
class BlackoutDateAdmin(admin.ModelAdmin):
    list_display = ('date','reason')
    ordering = ('date',)

@admin.register(PacingCap)
class PacingCapAdmin(admin.ModelAdmin):
    list_display = ('day_of_week','quarter_start_time','max_seats_15min')
    list_filter = ('day_of_week',)
    ordering = ('day_of_week','quarter_start_time')

@admin.register(StaffRequirement)
class StaffRequirementAdmin(admin.ModelAdmin):
    list_display = ('day_of_week','time_of_day','barmen','waiters','runners')
    list_filter = ('day_of_week',)
    ordering = ('day_of_week','time_of_day')

@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = ('desired_datetime','name','party_size','promoted')
    list_filter = ('promoted',)

# Loyalty Program Admin
@admin.register(LoyaltyTier)
class LoyaltyTierAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_points', 'max_points', 'discount_percentage', 'priority_booking', 'free_dessert')
    list_filter = ('priority_booking', 'free_dessert')
    ordering = ('min_points',)

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'tier', 'total_points', 'lifetime_points', 'last_visit', 'is_active')
    list_filter = ('tier', 'is_active', 'join_date')
    search_fields = ('first_name', 'last_name', 'email', 'phone_number')
    readonly_fields = ('join_date', 'lifetime_points')
    date_hierarchy = 'join_date'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('tier')

@admin.register(PointsTransaction)
class PointsTransactionAdmin(admin.ModelAdmin):
    list_display = ('customer', 'transaction_type', 'points', 'description', 'created_at')
    list_filter = ('transaction_type', 'created_at')
    search_fields = ('customer__first_name', 'customer__last_name', 'customer__email', 'description')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('customer', 'booking')

@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display = ('name', 'points_cost', 'discount_percentage', 'discount_amount', 'is_active', 'current_redemptions', 'max_redemptions')
    list_filter = ('is_active', 'valid_from', 'valid_until')
    search_fields = ('name', 'description')
    readonly_fields = ('current_redemptions', 'valid_from')

@admin.register(RewardRedemption)
class RewardRedemptionAdmin(admin.ModelAdmin):
    list_display = ('customer', 'reward', 'points_used', 'discount_applied', 'redeemed_at', 'is_used')
    list_filter = ('is_used', 'redeemed_at', 'used_at')
    search_fields = ('customer__first_name', 'customer__last_name', 'customer__email', 'reward__name')
    readonly_fields = ('redeemed_at',)
    date_hierarchy = 'redeemed_at'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('customer', 'reward', 'booking')
