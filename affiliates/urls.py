# affiliates/urls.py

from django.urls import path
from . import views

app_name = 'affiliates'

urlpatterns = [
    # Registration
    path('register/', views.AffiliateRegisterView.as_view(), name='register'),

    # Dashboard
    path('dashboard/', views.AffiliateDashboardView.as_view(), name='dashboard'),
    path('api/chart-data/', views.AffiliateDashboardAPIView.as_view(), name='chart_data'),

    # Product Links
    path('links/', views.AffiliateLinksView.as_view(), name='links'),

    # Referrals
    path('referrals/', views.AffiliateReferralsView.as_view(), name='referrals'),

    # Earnings
    path('earnings/', views.AffiliateEarningsView.as_view(), name='earnings'),

    # Payouts
    path('payouts/', views.AffiliatePayoutsView.as_view(), name='payouts'),
    path('withdraw/', views.RequestWithdrawalView.as_view(), name='withdraw'),
]
