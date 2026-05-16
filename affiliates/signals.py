# affiliates/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal


@receiver(post_save, sender='customers.Order')
def create_affiliate_commission(sender, instance, **kwargs):
    """
    When an order is marked as delivered, create an AffiliateSale
    and corresponding Commission if a referral code is attached.
    """
    from .models import AffiliateProfile, AffiliateSale, Commission

    order = instance

    # Only trigger for delivered orders
    if order.status != 'delivered':
        return

    # Skip if order already has an affiliate sale (prevent duplicate)
    if hasattr(order, 'affiliate_sale'):
        return

    # Skip cancelled/refunded orders
    if order.payment_status in ('refunded',):
        return

    # Get referral code from order (stored during checkout)
    ref_code = getattr(order, '_referral_code', None)

    # If no direct attribute, try to find from session store
    # The checkout view should have saved this
    if not ref_code:
        ref_code = getattr(order, 'affiliate_code', '')

    if not ref_code:
        return

    # Validate affiliate
    try:
        affiliate = AffiliateProfile.objects.get(
            referral_code=ref_code,
            status='approved'
        )
    except AffiliateProfile.DoesNotExist:
        return

    # Prevent self-referral (affiliate ordering their own product)
    if order.user and order.user == affiliate.user:
        return

    # Calculate commission
    rate = affiliate.get_effective_rate()
    commission_amount = (order.subtotal * Decimal(str(rate))) / Decimal('100')

    payout_delay = getattr(settings, 'AFFILIATE_PAYOUT_DELAY_DAYS', 7)

    # Create sale and commission
    sale = AffiliateSale.objects.create(
        affiliate=affiliate,
        order=order,
        sale_amount=order.subtotal,
    )

    Commission.objects.create(
        sale=sale,
        amount=commission_amount,
        rate=rate,
        status='pending',
        payable_after=timezone.now() + timedelta(days=payout_delay),
    )
