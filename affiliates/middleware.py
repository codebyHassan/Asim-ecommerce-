# affiliates/middleware.py

from django.conf import settings
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin
from .models import AffiliateProfile, ReferralClick


class ReferralTrackingMiddleware(MiddlewareMixin):
    """
    Tracks affiliate referral codes from URL parameters.
    Stores referral in cookie (30 days) and session.
    Creates a ReferralClick record for analytics.
    """

    def process_request(self, request):
        ref_code = request.GET.get('ref')
        if not ref_code:
            return None

        # Validate affiliate exists and is approved
        try:
            affiliate = AffiliateProfile.objects.get(
                referral_code=ref_code,
                status='approved'
            )
        except AffiliateProfile.DoesNotExist:
            return None

        # Prevent self-referral
        if request.user.is_authenticated and request.user == affiliate.user:
            return None

        # Store in session
        request.session['referral_code'] = ref_code

        # Record the click
        ip = self._get_client_ip(request)
        ReferralClick.objects.create(
            affiliate=affiliate,
            ip_address=ip,
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            referrer_url=request.META.get('HTTP_REFERER', '')[:500],
        )

        # Store the ref code so we can set the cookie in response
        request._affiliate_ref_code = ref_code

        return None

    def process_response(self, request, response):
        ref_code = getattr(request, '_affiliate_ref_code', None)
        if ref_code:
            cookie_days = getattr(settings, 'AFFILIATE_COOKIE_DAYS', 30)
            response.set_cookie(
                'affiliate_ref',
                ref_code,
                max_age=cookie_days * 24 * 60 * 60,
                httponly=True,
                samesite='Lax',
            )
        return response

    @staticmethod
    def _get_client_ip(request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '0.0.0.0')
