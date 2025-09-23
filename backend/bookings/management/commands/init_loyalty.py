# backend/bookings/management/commands/init_loyalty.py
"""
Django management command to initialize loyalty program tiers and sample rewards.
Run with: python manage.py init_loyalty
"""

from django.core.management.base import BaseCommand
from bookings.loyalty_service import initialize_loyalty_tiers
from bookings.models import Reward


class Command(BaseCommand):
    help = 'Initialize loyalty program tiers and sample rewards'

    def handle(self, *args, **options):
        self.stdout.write('Initializing loyalty program...')
        
        # Initialize tiers
        initialize_loyalty_tiers()
        self.stdout.write(
            self.style.SUCCESS('Successfully initialized loyalty tiers')
        )
        
        # Create sample rewards if they don't exist
        sample_rewards = [
            {
                'name': '10% Off Next Booking',
                'description': 'Get 10% off your next booking at BookEasy',
                'points_cost': 100,
                'discount_percentage': 10,
                'discount_amount': 0,
            },
            {
                'name': '$5 Off Any Booking',
                'description': 'Get $5 off any booking at BookEasy',
                'points_cost': 150,
                'discount_percentage': 0,
                'discount_amount': 5.00,
            },
            {
                'name': 'Free Dessert',
                'description': 'Complimentary dessert with your next booking',
                'points_cost': 200,
                'discount_percentage': 0,
                'discount_amount': 0,
            },
            {
                'name': '20% Off Next Booking',
                'description': 'Get 20% off your next booking at BookEasy',
                'points_cost': 300,
                'discount_percentage': 20,
                'discount_amount': 0,
            },
            {
                'name': 'Free Appetizer',
                'description': 'Complimentary appetizer with your next booking',
                'points_cost': 250,
                'discount_percentage': 0,
                'discount_amount': 0,
            },
        ]
        
        created_count = 0
        for reward_data in sample_rewards:
            reward, created = Reward.objects.get_or_create(
                name=reward_data['name'],
                defaults=reward_data
            )
            if created:
                created_count += 1
                self.stdout.write(f'Created reward: {reward.name}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} sample rewards')
        )
        
        self.stdout.write(
            self.style.SUCCESS('Loyalty program initialization complete!')
        )
