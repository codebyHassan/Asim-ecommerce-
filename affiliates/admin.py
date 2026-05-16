# affiliates/admin.py

import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone
from .models import AffiliateProfile, ReferralClick, AffiliateSale, Commission, Payout


def export_as_csv(modeladmin, request, queryset):
    """Generic CSV export action."""
    meta = modeladmin.model._meta
    field_names = [f.name for f in meta.fields]
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename={meta.verbose_name_plural}.csv'
    writer = csv.writer(response)
    writer.writerow(field_names)
    for obj in queryset:
        writer.writerow([getattr(obj, f) for f in field_names])
    return response

export_as_csv.short_description = "Export selected as CSV"


@admin.register(AffiliateProfile)
class AffiliateProfileAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'referral_code', 'status', 'phone',
        'bank_name', 'commission_rate', 'created_at', 'approved_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'user__email', 'referral_code', 'phone']
    readonly_fields = ['referral_code', 'created_at', 'updated_at', 'approved_at']
    actions = ['approve_affiliates', 'reject_affiliates', export_as_csv]

    fieldsets = (
        ('User', {
            'fields': ('user', 'referral_code', 'status', 'commission_rate'),
        }),
        ('Bank Details', {
            'fields': ('bank_account_title', 'bank_name', 'iban_account_number', 'phone'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'approved_at'),
            'classes': ('collapse',),
        }),
    )

    @admin.action(description="Approve selected affiliates")
    def approve_affiliates(self, request, queryset):
        updated = queryset.filter(status='pending').update(
            status='approved',
            approved_at=timezone.now()
        )
        self.message_user(request, f"{updated} affiliate(s) approved.")

    @admin.action(description="Reject selected affiliates")
    def reject_affiliates(self, request, queryset):
        updated = queryset.filter(status='pending').update(status='rejected')
        self.message_user(request, f"{updated} affiliate(s) rejected.")


@admin.register(ReferralClick)
class ReferralClickAdmin(admin.ModelAdmin):
    list_display = ['id', 'affiliate', 'product', 'ip_address', 'created_at']
    list_filter = ['created_at']
    search_fields = ['affiliate__referral_code', 'ip_address']
    readonly_fields = ['affiliate', 'product', 'ip_address', 'user_agent', 'referrer_url', 'created_at']


@admin.register(AffiliateSale)
class AffiliateSaleAdmin(admin.ModelAdmin):
    list_display = ['id', 'affiliate', 'order', 'sale_amount', 'created_at']
    list_filter = ['created_at']
    search_fields = ['affiliate__referral_code', 'order__order_number']
    readonly_fields = ['affiliate', 'order', 'sale_amount', 'created_at']
    actions = [export_as_csv]


@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'get_affiliate', 'get_order', 'amount', 'rate',
        'status', 'payable_after', 'approved_at', 'paid_at',
    ]
    list_filter = ['status', 'created_at', 'payable_after']
    search_fields = ['sale__affiliate__referral_code', 'sale__order__order_number']
    readonly_fields = ['sale', 'amount', 'rate', 'created_at']
    actions = ['approve_commissions', 'mark_as_paid', export_as_csv]

    @admin.display(description="Affiliate")
    def get_affiliate(self, obj):
        return obj.sale.affiliate.referral_code

    @admin.display(description="Order")
    def get_order(self, obj):
        return obj.sale.order.order_number

    @admin.action(description="Approve selected commissions")
    def approve_commissions(self, request, queryset):
        updated = queryset.filter(status='pending').update(
            status='approved',
            approved_at=timezone.now()
        )
        self.message_user(request, f"{updated} commission(s) approved.")

    @admin.action(description="Mark selected as Paid")
    def mark_as_paid(self, request, queryset):
        updated = queryset.filter(status='approved').update(
            status='paid',
            paid_at=timezone.now()
        )
        self.message_user(request, f"{updated} commission(s) marked as paid.")


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'affiliate', 'amount', 'status',
        'transaction_id', 'payment_date', 'created_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['affiliate__referral_code', 'transaction_id']
    actions = ['mark_completed', export_as_csv]

    @admin.action(description="Mark selected payouts as Completed")
    def mark_completed(self, request, queryset):
        updated = queryset.filter(status__in=['pending', 'processing']).update(
            status='completed',
            payment_date=timezone.now()
        )
        self.message_user(request, f"{updated} payout(s) marked as completed.")
