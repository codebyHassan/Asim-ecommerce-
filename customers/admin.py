# customers/admin.py

from django.contrib import admin
from django.db import models
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold_markdown.widgets import MarkdownWidget
from .models import (
    SiteSettings, ShippingMethod, ShippingZone, Category, ProductLabel,
    Product, ProductImage, Review, CustomerProfile, ShippingAddress,
    Wishlist, Coupon, Order, OrderItem, OrderStatusHistory, PaymentTransaction,
    Banner
)


@admin.register(Banner)
class BannerAdmin(ModelAdmin):
    """Admin for managing homepage banners."""
    
    list_display = ['title', 'order', 'is_active', 'created_at']
    list_editable = ['order', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['title', 'subtitle']


@admin.register(SiteSettings)
class SiteSettingsAdmin(ModelAdmin):
    """Admin for global site settings - singleton model."""
    
    list_display = ['site_name', 'tax_rate', 'free_shipping_threshold']
    
    def has_add_permission(self, request):
        # Only allow one instance
        return not SiteSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ShippingMethod)
class ShippingMethodAdmin(ModelAdmin):
    """Admin for shipping methods configuration."""
    
    formfield_overrides = {
        models.TextField: {"widget": MarkdownWidget}
    }
    
    list_display = ['name', 'base_charge', 'charge_per_kg', 'get_delivery_estimate', 'is_active', 'is_default']
    list_editable = ['is_active', 'is_default']
    list_filter = ['is_active', 'is_default']
    search_fields = ['name']


@admin.register(ShippingZone)
class ShippingZoneAdmin(ModelAdmin):
    """Admin for shipping zones."""
    
    list_display = ['name', 'additional_charge', 'is_serviceable']
    list_editable = ['is_serviceable']
    list_filter = ['is_serviceable']


class ProductImageInline(admin.TabularInline):
    """Inline for product images."""
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    """Admin for product categories."""
    
    formfield_overrides = {
        models.TextField: {"widget": MarkdownWidget}
    }
    
    list_display = ['name', 'parent', 'is_active', 'is_featured', 'order', 'get_product_count']
    list_editable = ['is_active', 'is_featured', 'order']
    list_filter = ['is_active', 'is_featured', 'parent']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    
    def get_product_count(self, obj):
        return obj.products.count()
    get_product_count.short_description = 'Products'


@admin.register(ProductLabel)
class ProductLabelAdmin(ModelAdmin):
    """Admin for product labels."""
    
    list_display = ['name', 'color_preview', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    
    def color_preview(self, obj):
        return format_html(
            '<span style="background:{}; color:{}; padding: 2px 8px; border-radius: 3px;">{}</span>',
            obj.color, obj.text_color, obj.name
        )
    color_preview.short_description = 'Preview'


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    """Comprehensive admin for products."""
    
    formfield_overrides = {
        models.TextField: {"widget": MarkdownWidget}
    }
    
    list_display = ['name', 'sku', 'category', 'price', 'wholesale_price', 'stock', 'is_active', 'is_featured']
    list_editable = ['is_active', 'is_featured', 'stock']
    list_filter = ['is_active', 'is_featured', 'category', 'labels', 'created_at']
    search_fields = ['name', 'sku', 'description']
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ['labels']
    inlines = [ProductImageInline]
    readonly_fields = ['view_count', 'sales_count', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'slug', 'sku', 'category', 'labels')
        }),
        ('Description', {
            'fields': ('short_description', 'description', 'specifications')
        }),
        ('Pricing', {
            'fields': ('price', 'discounted_price', 'wholesale_price', 'moq', 'cost_price')
        }),
        ('Inventory', {
            'fields': ('stock', 'low_stock_threshold', 'weight_kg')
        }),
        ('Media', {
            'fields': ('image',)
        }),
        ('SEO', {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_active', 'is_featured')
        }),
        ('Statistics', {
            'fields': ('view_count', 'sales_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    """Admin for product reviews."""
    
    formfield_overrides = {
        models.TextField: {"widget": MarkdownWidget}
    }
    
    list_display = ['product', 'user', 'rating', 'is_verified_purchase', 'is_approved', 'created_at']
    list_editable = ['is_approved']
    list_filter = ['rating', 'is_verified_purchase', 'is_approved', 'created_at']
    search_fields = ['product__name', 'user__username', 'comment']


@admin.register(Coupon)
class CouponAdmin(ModelAdmin):
    """Admin for coupon management."""
    
    list_display = ['code', 'discount_type', 'discount_value', 'min_cart_value', 'usage_count', 'is_valid', 'is_active', 'valid_until']
    list_editable = ['is_active']
    list_filter = ['discount_type', 'is_active', 'valid_from', 'valid_until']
    search_fields = ['code']
    readonly_fields = ['usage_count']
    
    def is_valid(self, obj):
        return obj.is_valid
    is_valid.boolean = True
    is_valid.short_description = 'Valid'


class OrderItemInline(admin.TabularInline):
    """Inline for order items."""
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_sku', 'unit_price', 'total_price']


class OrderStatusHistoryInline(admin.TabularInline):
    """Inline for order status history."""
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ['status', 'notes', 'created_at', 'created_by']


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    """Comprehensive admin for orders."""
    
    list_display = ['order_number', 'user', 'email', 'status', 'payment_status', 'total_amount', 'created_at']
    list_filter = ['status', 'payment_status', 'created_at', 'shipping_method']
    search_fields = ['order_number', 'email', 'phone', 'shipping_name']
    readonly_fields = ['order_number', 'tracking_number', 'subtotal', 'shipping_charge', 'tax_amount', 'discount_amount', 'total_amount', 'created_at', 'updated_at']
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    
    fieldsets = (
        ('Order Info', {
            'fields': ('order_number', 'tracking_number', 'user', 'email', 'phone')
        }),
        ('Shipping', {
            'fields': ('shipping_name', 'shipping_address', 'shipping_city', 'shipping_state', 'shipping_postal_code', 'shipping_country', 'shipping_method')
        }),
        ('Amounts', {
            'fields': ('subtotal', 'shipping_charge', 'tax_amount', 'discount_amount', 'total_amount', 'coupon_code')
        }),
        ('Status', {
            'fields': ('status', 'payment_status', 'payment_method', 'payment_id', 'payment_reference')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at', 'paid_at', 'shipped_at', 'delivered_at'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('customer_notes', 'admin_notes'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_processing', 'mark_as_shipped', 'mark_as_delivered']
    
    def mark_as_processing(self, request, queryset):
        queryset.update(status='processing')
        self.message_user(request, f"{queryset.count()} orders marked as processing.")
    mark_as_processing.short_description = "Mark selected as Processing"
    
    def mark_as_shipped(self, request, queryset):
        for order in queryset:
            order.status = 'shipped'
            order.generate_tracking_number()
            order.shipped_at = timezone.now()
            order.save()
            OrderStatusHistory.objects.create(
                order=order,
                status='shipped',
                notes='Order has been shipped',
                created_by=request.user
            )
        self.message_user(request, f"{queryset.count()} orders marked as shipped.")
    mark_as_shipped.short_description = "Mark selected as Shipped"
    
    def mark_as_delivered(self, request, queryset):
        from django.utils import timezone
        for order in queryset:
            order.status = 'delivered'
            order.delivered_at = timezone.now()
            order.save()
            OrderStatusHistory.objects.create(
                order=order,
                status='delivered',
                notes='Order has been delivered',
                created_by=request.user
            )
        self.message_user(request, f"{queryset.count()} orders marked as delivered.")
    mark_as_delivered.short_description = "Mark selected as Delivered"


@admin.register(CustomerProfile)
class CustomerProfileAdmin(ModelAdmin):
    list_display = ['user', 'phone', 'created_at']
    search_fields = ['user__username', 'user__email', 'phone']


@admin.register(ShippingAddress)
class ShippingAddressAdmin(ModelAdmin):
    list_display = ['user', 'full_name', 'city', 'state', 'is_default']
    list_filter = ['is_default', 'state']
    search_fields = ['user__username', 'full_name', 'city']


@admin.register(Wishlist)
class WishlistAdmin(ModelAdmin):
    list_display = ['user', 'product', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'product__name']


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(ModelAdmin):
    list_display = ['transaction_id', 'order', 'transaction_type', 'amount', 'status', 'created_at']
    list_filter = ['transaction_type', 'status', 'created_at']
    search_fields = ['transaction_id', 'order__order_number']
    readonly_fields = ['transaction_id', 'order', 'transaction_type', 'amount', 'status', 'gateway_response', 'created_at']