from django.contrib import admin
from .models import RestaurantConfig, Bookings
from .models import SlotCapacity, BlackoutDate, PacingCap, StaffRequirement, WaitlistEntry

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
