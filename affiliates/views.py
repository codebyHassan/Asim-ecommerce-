# affiliates/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.views import View
from django.http import JsonResponse
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.conf import settings
from django.urls import reverse
from datetime import timedelta
from decimal import Decimal

from .models import AffiliateProfile, ReferralClick, AffiliateSale, Commission, Payout
from .forms import AffiliateRegistrationForm, WithdrawalRequestForm
from customers.models import Product


class AffiliateRequiredMixin(LoginRequiredMixin):
    """Mixin that ensures user is an approved affiliate."""
    login_url = None  # Will use settings.LOGIN_URL

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        try:
            profile = request.user.affiliate_profile
            if profile.status != 'approved':
                messages.warning(request, "Your affiliate account is pending approval.")
                return redirect('affiliates:register')
        except AffiliateProfile.DoesNotExist:
            messages.info(request, "Please register as an affiliate first.")
            return redirect('affiliates:register')
        return super().dispatch(request, *args, **kwargs)


class AffiliateRegisterView(LoginRequiredMixin, View):
    """
    Register as an affiliate.
    After successful registration, user is logged out and redirected to login.
    """

    def get(self, request):
        # If already an affiliate, redirect based on status
        try:
            profile = request.user.affiliate_profile
            if profile.status == 'approved':
                return redirect('affiliates:dashboard')
            elif profile.status == 'pending':
                messages.info(request, "Your affiliate application is under review.")
                return render(request, 'affiliates/register_pending.html', {
                    'page_title': 'Application Pending',
                })
            elif profile.status == 'rejected':
                messages.error(request, "Your application was rejected. You may re-apply.")
        except AffiliateProfile.DoesNotExist:
            pass

        form = AffiliateRegistrationForm()
        return render(request, 'affiliates/register.html', {
            'form': form,
            'page_title': 'Become an Affiliate',
        })

    def post(self, request):
        # Check for existing profile
        try:
            existing = request.user.affiliate_profile
            if existing.status == 'approved':
                return redirect('affiliates:dashboard')
            elif existing.status == 'pending':
                messages.info(request, "Your application is already under review.")
                return redirect('affiliates:register')
            # If rejected, allow re-application by updating
            form = AffiliateRegistrationForm(request.POST, instance=existing)
        except AffiliateProfile.DoesNotExist:
            form = AffiliateRegistrationForm(request.POST)

        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = request.user
            profile.status = 'pending'
            profile.approved_at = None
            profile.save()

            # Log the user out and redirect to login
            auth_logout(request)
            messages.success(
                request,
                "Your affiliate application has been submitted! "
                "Please log in again to check your status."
            )
            return redirect(settings.LOGIN_URL)

        return render(request, 'affiliates/register.html', {
            'form': form,
            'page_title': 'Become an Affiliate',
        })


class AffiliateDashboardView(AffiliateRequiredMixin, View):
    """Main affiliate dashboard with KPIs."""

    def get(self, request):
        profile = request.user.affiliate_profile

        # KPI calculations
        total_clicks = profile.clicks.count()
        total_sales = profile.sales.count()
        conversion_rate = (total_sales / total_clicks * 100) if total_clicks > 0 else 0

        commissions = Commission.objects.filter(sale__affiliate=profile)
        total_earnings = commissions.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        pending_commission = commissions.filter(status='pending').aggregate(total=Sum('amount'))['total'] or Decimal('0')
        approved_commission = commissions.filter(status='approved').aggregate(total=Sum('amount'))['total'] or Decimal('0')
        paid_commission = commissions.filter(status='paid').aggregate(total=Sum('amount'))['total'] or Decimal('0')

        # Recent referrals
        recent_sales = AffiliateSale.objects.filter(
            affiliate=profile
        ).select_related('order', 'commission')[:5]

        context = {
            'profile': profile,
            'total_clicks': total_clicks,
            'total_sales': total_sales,
            'conversion_rate': round(conversion_rate, 1),
            'total_earnings': total_earnings,
            'pending_commission': pending_commission,
            'approved_commission': approved_commission,
            'paid_commission': paid_commission,
            'recent_sales': recent_sales,
            'page_title': 'Affiliate Dashboard',
            'active_page': 'dashboard',
        }
        return render(request, 'affiliates/dashboard.html', context)


class AffiliateDashboardAPIView(AffiliateRequiredMixin, View):
    """JSON API for Chart.js data."""

    def get(self, request):
        profile = request.user.affiliate_profile
        days = int(request.GET.get('days', 7))
        start_date = timezone.now() - timedelta(days=days)

        # Clicks per day
        clicks_data = (
            ReferralClick.objects.filter(
                affiliate=profile,
                created_at__gte=start_date
            )
            .annotate(date=TruncDate('created_at'))
            .values('date')
            .annotate(count=Count('id'))
            .order_by('date')
        )

        # Sales per day
        sales_data = (
            AffiliateSale.objects.filter(
                affiliate=profile,
                created_at__gte=start_date
            )
            .annotate(date=TruncDate('created_at'))
            .values('date')
            .annotate(
                count=Count('id'),
                revenue=Sum('sale_amount')
            )
            .order_by('date')
        )

        # Build date range
        labels = []
        clicks = []
        sales = []
        for i in range(days):
            d = (start_date + timedelta(days=i + 1)).date()
            labels.append(d.strftime('%b %d'))
            click_count = next((c['count'] for c in clicks_data if c['date'] == d), 0)
            sale_count = next((s['count'] for s in sales_data if s['date'] == d), 0)
            clicks.append(click_count)
            sales.append(sale_count)

        return JsonResponse({
            'labels': labels,
            'clicks': clicks,
            'sales': sales,
        })


class AffiliateLinksView(AffiliateRequiredMixin, View):
    """View all products with affiliate link generation."""

    def get(self, request):
        profile = request.user.affiliate_profile
        products = Product.objects.filter(is_active=True).select_related('category')

        search = request.GET.get('q', '')
        if search:
            products = products.filter(
                Q(name__icontains=search) | Q(sku__icontains=search)
            )

        base_url = request.build_absolute_uri('/')[:-1]  # Remove trailing slash

        context = {
            'products': products,
            'referral_code': profile.referral_code,
            'base_url': base_url,
            'search': search,
            'page_title': 'Affiliate Links',
            'active_page': 'links',
        }
        return render(request, 'affiliates/links.html', context)


class AffiliateReferralsView(AffiliateRequiredMixin, View):
    """View referral click history."""

    def get(self, request):
        profile = request.user.affiliate_profile
        clicks = profile.clicks.all().select_related('product')[:100]

        context = {
            'clicks': clicks,
            'page_title': 'Referral Clicks',
            'active_page': 'referrals',
        }
        return render(request, 'affiliates/referrals.html', context)


class AffiliateEarningsView(AffiliateRequiredMixin, View):
    """View commission history."""

    def get(self, request):
        profile = request.user.affiliate_profile
        commissions = Commission.objects.filter(
            sale__affiliate=profile
        ).select_related('sale', 'sale__order')

        # Filter by status
        status_filter = request.GET.get('status', '')
        if status_filter in ('pending', 'approved', 'paid'):
            commissions = commissions.filter(status=status_filter)

        context = {
            'commissions': commissions,
            'status_filter': status_filter,
            'page_title': 'Earnings',
            'active_page': 'earnings',
        }
        return render(request, 'affiliates/earnings.html', context)


class AffiliatePayoutsView(AffiliateRequiredMixin, View):
    """View payout history and request withdrawals."""

    def get(self, request):
        profile = request.user.affiliate_profile
        payouts = profile.payouts.all()

        # Calculate available balance
        approved_commission = Commission.objects.filter(
            sale__affiliate=profile,
            status='approved',
            payable_after__lte=timezone.now(),
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        total_paid = profile.payouts.filter(
            status__in=['pending', 'processing', 'completed']
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        available_balance = approved_commission - total_paid

        form = WithdrawalRequestForm()

        context = {
            'payouts': payouts,
            'available_balance': max(available_balance, Decimal('0')),
            'form': form,
            'page_title': 'Payouts',
            'active_page': 'payouts',
        }
        return render(request, 'affiliates/payouts.html', context)


class RequestWithdrawalView(AffiliateRequiredMixin, View):
    """Handle withdrawal request."""

    def post(self, request):
        profile = request.user.affiliate_profile
        form = WithdrawalRequestForm(request.POST)

        if form.is_valid():
            amount = form.cleaned_data['amount']

            # Calculate available balance
            approved_commission = Commission.objects.filter(
                sale__affiliate=profile,
                status='approved',
                payable_after__lte=timezone.now(),
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

            total_pending_payouts = profile.payouts.filter(
                status__in=['pending', 'processing']
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

            available = approved_commission - total_pending_payouts

            if amount > available:
                messages.error(request, f"Insufficient balance. Available: ₨{available:.2f}")
                return redirect('affiliates:payouts')

            Payout.objects.create(
                affiliate=profile,
                amount=amount,
            )
            messages.success(request, f"Withdrawal request for ₨{amount:.2f} submitted successfully!")

        return redirect('affiliates:payouts')
