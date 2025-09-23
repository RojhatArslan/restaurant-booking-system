# backend/bookings/loyalty_service.py
"""
Loyalty Program Service
Handles all loyalty program logic including points, tiers, and rewards.
University-level implementation with clear documentation.
"""

from django.utils import timezone
from datetime import timedelta
from .models import Customer, PointsTransaction, LoyaltyTier, Reward, RewardRedemption, Bookings


class LoyaltyService:
    """
    Service class to handle all loyalty program operations.
    This keeps the business logic separate from views for better organization.
    """
    
    # Points earning rates
    POINTS_PER_DOLLAR = 1  # 1 point per dollar spent (example)
    POINTS_PER_BOOKING = 10  # Base points for making a booking
    POINTS_PER_PARTY_MEMBER = 2  # Bonus points per party member
    
    @staticmethod
    def get_or_create_customer(email, first_name=None, last_name=None, phone=None):
        """
        Get existing customer or create new one.
        Returns (customer, created) tuple.
        """
        try:
            customer = Customer.objects.get(email=email)
            return customer, False
        except Customer.DoesNotExist:
            # Create new customer
            customer = Customer.objects.create(
                email=email,
                first_name=first_name or email.split('@')[0],
                last_name=last_name or '',
                phone_number=phone or '',
                tier=LoyaltyTier.objects.filter(name='bronze').first()
            )
            return customer, True
    
    @staticmethod
    def award_booking_points(booking):
        """
        Award points for a successful booking.
        Points are calculated based on party size and booking value.
        """
        try:
            customer, created = LoyaltyService.get_or_create_customer(
                email=booking.email,
                first_name=booking.name.split()[0] if booking.name else None,
                last_name=' '.join(booking.name.split()[1:]) if len(booking.name.split()) > 1 else None,
                phone=booking.phone_number
            )
            
            # Calculate points
            base_points = LoyaltyService.POINTS_PER_BOOKING
            party_bonus = booking.party_size * LoyaltyService.POINTS_PER_PARTY_MEMBER
            total_points = base_points + party_bonus
            
            # Create points transaction
            PointsTransaction.objects.create(
                customer=customer,
                transaction_type='earned',
                points=total_points,
                description=f"Booking reward - {booking.party_size} people",
                booking=booking
            )
            
            # Update customer points
            customer.total_points += total_points
            customer.lifetime_points += total_points
            customer.last_visit = timezone.now()
            customer.save()
            
            # Update tier
            customer.update_tier()
            
            return customer, total_points
            
        except Exception as e:
            print(f"Error awarding booking points: {e}")
            return None, 0
    
    @staticmethod
    def award_birthday_bonus(customer):
        """
        Award birthday bonus points if it's the customer's birthday.
        """
        if not customer.date_of_birth:
            return False
        
        today = timezone.now().date()
        if (customer.date_of_birth.month == today.month and 
            customer.date_of_birth.day == today.day):
            
            # Check if already awarded this year
            this_year = today.year
            existing_bonus = PointsTransaction.objects.filter(
                customer=customer,
                transaction_type='bonus',
                description__contains=f'Birthday bonus {this_year}'
            ).exists()
            
            if not existing_bonus:
                bonus_points = customer.tier.birthday_reward if customer.tier else 50
                
                PointsTransaction.objects.create(
                    customer=customer,
                    transaction_type='bonus',
                    points=bonus_points,
                    description=f'Birthday bonus {this_year}'
                )
                
                customer.total_points += bonus_points
                customer.lifetime_points += bonus_points
                customer.save()
                
                return True
        
        return False
    
    @staticmethod
    def get_available_rewards(customer):
        """
        Get all available rewards for a customer based on their points.
        """
        available_rewards = []
        
        for reward in Reward.objects.filter(is_active=True):
            if (reward.is_available() and 
                customer.total_points >= reward.points_cost):
                available_rewards.append(reward)
        
        return available_rewards
    
    @staticmethod
    def redeem_reward(customer, reward, booking=None):
        """
        Redeem a reward for points.
        Returns (success, message) tuple.
        """
        if not reward.is_available():
            return False, "Reward is no longer available"
        
        if customer.total_points < reward.points_cost:
            return False, "Insufficient points"
        
        # Create redemption record
        redemption = RewardRedemption.objects.create(
            customer=customer,
            reward=reward,
            booking=booking,
            points_used=reward.points_cost,
            discount_applied=reward.discount_amount
        )
        
        # Deduct points
        PointsTransaction.objects.create(
            customer=customer,
            transaction_type='redeemed',
            points=-reward.points_cost,
            description=f"Redeemed: {reward.name}",
            booking=booking
        )
        
        customer.total_points -= reward.points_cost
        customer.save()
        
        # Update reward redemption count
        reward.current_redemptions += 1
        reward.save()
        
        return True, f"Successfully redeemed {reward.name}"
    
    @staticmethod
    def get_customer_stats(customer):
        """
        Get comprehensive customer statistics.
        """
        recent_transactions = PointsTransaction.objects.filter(
            customer=customer
        ).order_by('-created_at')[:10]
        
        total_redemptions = RewardRedemption.objects.filter(
            customer=customer
        ).count()
        
        available_rewards = LoyaltyService.get_available_rewards(customer)
        
        # Calculate points to next tier
        next_tier = None
        points_to_next = 0
        
        if customer.tier:
            higher_tiers = LoyaltyTier.objects.filter(
                min_points__gt=customer.tier.min_points
            ).order_by('min_points')
            
            if higher_tiers.exists():
                next_tier = higher_tiers.first()
                points_to_next = next_tier.min_points - customer.total_points
        
        return {
            'customer': customer,
            'recent_transactions': recent_transactions,
            'total_redemptions': total_redemptions,
            'available_rewards': available_rewards,
            'next_tier': next_tier,
            'points_to_next': points_to_next
        }
    
    @staticmethod
    def expire_old_points():
        """
        Expire points older than 1 year (if needed).
        This could be run as a scheduled task.
        """
        one_year_ago = timezone.now() - timedelta(days=365)
        
        # This is a simplified version - in production you'd want more sophisticated logic
        expired_transactions = PointsTransaction.objects.filter(
            created_at__lt=one_year_ago,
            transaction_type='earned',
            expires_at__isnull=True
        )
        
        for transaction in expired_transactions:
            # Mark as expired
            PointsTransaction.objects.create(
                customer=transaction.customer,
                transaction_type='expired',
                points=-transaction.points,
                description=f"Points expired from {transaction.created_at.date()}"
            )
            
            # Update customer total
            transaction.customer.total_points = max(0, transaction.customer.total_points - transaction.points)
            transaction.customer.save()
        
        return expired_transactions.count()


def initialize_loyalty_tiers():
    """
    Initialize default loyalty tiers if they don't exist.
    This should be run after migrations.
    """
    tiers_data = [
        {
            'name': 'bronze',
            'min_points': 0,
            'max_points': 199,
            'discount_percentage': 0,
            'priority_booking': False,
            'free_dessert': False,
            'birthday_reward': 25,
            'color': '#CD7F32'
        },
        {
            'name': 'silver',
            'min_points': 200,
            'max_points': 499,
            'discount_percentage': 5,
            'priority_booking': False,
            'free_dessert': False,
            'birthday_reward': 50,
            'color': '#C0C0C0'
        },
        {
            'name': 'gold',
            'min_points': 500,
            'max_points': 999,
            'discount_percentage': 10,
            'priority_booking': True,
            'free_dessert': True,
            'birthday_reward': 100,
            'color': '#FFD700'
        },
        {
            'name': 'platinum',
            'min_points': 1000,
            'max_points': None,
            'discount_percentage': 15,
            'priority_booking': True,
            'free_dessert': True,
            'birthday_reward': 200,
            'color': '#E5E4E2'
        }
    ]
    
    for tier_data in tiers_data:
        tier, created = LoyaltyTier.objects.get_or_create(
            name=tier_data['name'],
            defaults=tier_data
        )
        if created:
            print(f"Created {tier_data['name']} tier")
    
    return True
