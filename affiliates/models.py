# affiliates/models.py

from django.db import models
from django.contrib.auth.models import User
from django.conf import settings
from django.utils import timezone
import uuid
import string
import random


class AffiliateProfile(models.Model):
    """
    Affiliate profile linked 1:1 to User.
    Contains bank info, referral code, and approval status.
    """
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='affiliate_profile'
    )
    referral_code = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending'
    )
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10,
        help_text="Commission rate (%) set by admin."
    )

    # Bank Details
    bank_account_title = models.CharField(max_length=100)
    bank_name = models.CharField(max_length=100)
    iban_account_number = models.CharField(
        max_length=50,
        verbose_name="IBAN / Account Number"
    )
    phone = models.CharField(max_length=20)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Affiliate Profile"
        verbose_name_plural = "Affiliate Profiles"

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.referral_code})"

    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = self._generate_referral_code()
        if self.status == 'approved' and not self.approved_at:
            self.approved_at = timezone.now()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_referral_code():
        """Generate unique 8-char alphanumeric referral code."""
        while True:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            if not AffiliateProfile.objects.filter(referral_code=code).exists():
                return code

    def get_effective_rate(self):
        """Return commission rate (own or global default)."""
        if self.commission_rate is not None:
            return self.commission_rate
        return getattr(settings, 'AFFILIATE_COMMISSION_RATE', 10)

    @property
    def is_approved(self):
        return self.status == 'approved'


class ReferralClick(models.Model):
    """
    Tracks each click on an affiliate referral link.
    """
    affiliate = models.ForeignKey(
        AffiliateProfile,
        on_delete=models.CASCADE,
        related_name='clicks'
    )
    product = models.ForeignKey(
        'customers.Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referral_clicks'
    )
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    referrer_url = models.URLField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Referral Click"

    def __str__(self):
        return f"Click #{self.pk} → {self.affiliate.referral_code}"


class AffiliateSale(models.Model):
    """
    Links a completed order to an affiliate.
    One order can only have one affiliate sale (unique constraint).
    """
    affiliate = models.ForeignKey(
        AffiliateProfile,
        on_delete=models.CASCADE,
        related_name='sales'
    )
    order = models.OneToOneField(
        'customers.Order',
        on_delete=models.CASCADE,
        related_name='affiliate_sale'
    )
    sale_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Affiliate Sale"

    def __str__(self):
        return f"Sale #{self.order.order_number} → {self.affiliate.referral_code}"


class Commission(models.Model):
    """
    Commission record for each affiliate sale.
    """
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('paid', 'Paid'),
    )

    sale = models.OneToOneField(
        AffiliateSale,
        on_delete=models.CASCADE,
        related_name='commission'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Commission rate applied (%)"
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending'
    )
    payable_after = models.DateTimeField(
        help_text="Commission becomes payable after this date"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Commission ₨{self.amount} ({self.get_status_display()})"

    @property
    def is_payable(self):
        return (
            self.status == 'approved'
            and timezone.now() >= self.payable_after
        )


class Payout(models.Model):
    """
    Withdrawal / payout record for affiliate.
    """
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
    )

    affiliate = models.ForeignKey(
        AffiliateProfile,
        on_delete=models.CASCADE,
        related_name='payouts'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default='pending'
    )
    transaction_id = models.CharField(max_length=100, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Payout ₨{self.amount} → {self.affiliate.referral_code} ({self.get_status_display()})"
