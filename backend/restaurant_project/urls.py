"""
URL configuration for restaurant_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from bookings import views


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('booking/', views.create_booking, name='create_booking'),
    path('booking-success/', views.booking_success, name='booking_success'),
    path('bookings/', views.bookings_list, name='bookings_list'),
    path('availability/', views.availability, name='availability'),
    path('waitlist/join/', views.join_waitlist, name='join_waitlist'),
    path('admin-entry/', views.admin_entry, name='admin_entry'),
    path('manage/<uuid:token>/', views.manage_booking, name='manage_booking'),
    path('cancel/<uuid:token>/', views.cancel_booking, name='cancel_booking'),
    path('accounts/', include('django.contrib.auth.urls')),  # login, logout, password management
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    path('staff-dashboard/', views.staff_dashboard, name='staff_dashboard'),
    
    # Loyalty Program URLs
    path('loyalty/', views.loyalty_dashboard, name='loyalty_dashboard'),
    path('loyalty/signup/', views.loyalty_signup, name='loyalty_signup'),
    path('loyalty/rewards/', views.rewards_catalog, name='rewards_catalog'),
    path('loyalty/redeem/<int:reward_id>/', views.redeem_reward, name='redeem_reward'),
    path('loyalty/admin/', views.loyalty_admin, name='loyalty_admin'),
]

