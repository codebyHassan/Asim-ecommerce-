# customers/models.py

from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
import uuid


class SiteSettings(models.Model):
    """
    Global site settings - singleton model for site-wide configurations.
    Controls shipping charges, tax rates, and other global settings.
    """
    site_name = models.CharField(max_length=100, default="ModernShop")
    site_tagline = models.CharField(max_length=200, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    
    # Tax & Shipping
    tax_rate = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        help_text="Tax percentage (e.g., 18 for 18%)"
    )
    free_shipping_threshold = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=500,
        help_text="Orders above this amount get free shipping"
    )
    
    # SEO
    meta_title = models.CharField(max_length=60, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)
    
    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"
    
    def __str__(self):
        return self.site_name
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists (singleton pattern)
        self.pk = 1
        super().save(*args, **kwargs)
    
    @classmethod
    def get_settings(cls):
        settings, _ = cls.objects.get_or_create(pk=1)
        return settings


class ShippingMethod(models.Model):
    """
    Shipping methods stored in database - fully admin configurable.
    Supports flat rate, weight-based, or region-based pricing.
    """
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    base_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    charge_per_kg = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0,
        help_text="Additional charge per kg of product weight"
    )
    min_delivery_days = models.PositiveIntegerField(default=3)
    max_delivery_days = models.PositiveIntegerField(default=7)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['base_charge']
    
    def __str__(self):
        return f"{self.name} - ₹{self.base_charge}"
    
    def calculate_charge(self, weight_kg=0, cart_total=0):
        """Calculate shipping charge based on weight and cart total."""
        settings = SiteSettings.get_settings()
        
        # Free shipping check
        if cart_total >= settings.free_shipping_threshold:
            return Decimal('0.00')
        
        # Base charge + weight-based charge
        total_charge = self.base_charge + (self.charge_per_kg * Decimal(str(weight_kg)))
        return total_charge
    
    def get_delivery_estimate(self):
        """Return delivery estimate string."""
        if self.min_delivery_days == self.max_delivery_days:
            return f"{self.min_delivery_days} days"
        return f"{self.min_delivery_days}-{self.max_delivery_days} days"
    
    def save(self, *args, **kwargs):
        # Ensure only one default shipping method
        if self.is_default:
            ShippingMethod.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)


class ShippingZone(models.Model):
    """
    Region-based shipping zones for location-specific charges.
    """
    name = models.CharField(max_length=100)
    states = models.TextField(help_text="Comma-separated state names")
    additional_charge = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0,
        help_text="Additional charge for this zone"
    )
    is_serviceable = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name
    
    def get_states_list(self):
        return [s.strip().lower() for s in self.states.split(',')]


class Category(models.Model):
    """
    Product categories with parent-child hierarchy support.
    Enables multi-level navigation and SEO-friendly URLs.
    """
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    parent = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='subcategories'
    )
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True)
    
    # SEO Fields
    meta_title = models.CharField(max_length=60, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)
    
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['order', 'name']
    
    def __str__(self):
        if self.parent:
            return f"{self.parent.name} → {self.name}"
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('customers:category_products', kwargs={'slug': self.slug})
    
    def get_all_subcategories(self):
        """Get all nested subcategories recursively."""
        subcats = list(self.subcategories.filter(is_active=True))
        for subcat in self.subcategories.filter(is_active=True):
            subcats.extend(subcat.get_all_subcategories())
        return subcats
    
    def get_breadcrumbs(self):
        """Generate breadcrumb trail for navigation."""
        breadcrumbs = []
        current = self
        while current:
            breadcrumbs.insert(0, current)
            current = current.parent
        return breadcrumbs
    
    def get_product_count(self):
        """Count products in this category and all subcategories."""
        categories = [self] + self.get_all_subcategories()
        return Product.objects.filter(
            category__in=categories, 
            is_active=True
        ).count()


class ProductLabel(models.Model):
    """
    Dynamic product labels (New, Sale, Best Seller, etc.)
    """
    name = models.CharField(max_length=50)
    slug = models.SlugField(max_length=60, unique=True, blank=True)
    color = models.CharField(
        max_length=7, 
        default="#000000",
        help_text="Hex color code (e.g., #FF0000)"
    )
    text_color = models.CharField(max_length=7, default="#FFFFFF")
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    """
    Core product model with comprehensive ecommerce features.
    Supports variants, multiple images, SEO, and inventory tracking.
    """
    # Basic Info
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    sku = models.CharField(max_length=50, unique=True)
    category = models.ForeignKey(
        Category, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='products'
    )
    labels = models.ManyToManyField(ProductLabel, blank=True)
    
    # Descriptions
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    specifications = models.TextField(
        blank=True, 
        help_text="Product specifications in key:value format, one per line"
    )
    
    # Pricing
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discounted_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    cost_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Cost price for profit calculation"
    )
    
    # Wholesale Pricing
    wholesale_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Special price for bulk/wholesale orders"
    )
    moq = models.PositiveIntegerField(
        default=1,
        help_text="Minimum Order Quantity for wholesale pricing"
    )
    
    # Inventory
    stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    weight_kg = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        help_text="Weight in kilograms for shipping calculation"
    )
    
    # Media
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    
    # SEO Fields
    meta_title = models.CharField(max_length=60, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)
    
    # Statistics
    view_count = models.PositiveIntegerField(default=0)
    sales_count = models.PositiveIntegerField(default=0)
    
    # Status
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
            # Ensure unique slug
            counter = 1
            original_slug = self.slug
            while Product.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{original_slug}-{counter}"
                counter += 1
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('customers:product_detail', kwargs={'slug': self.slug})
    
    @property
    def current_price(self):
        """Return discounted price if available, else regular price."""
        if self.discounted_price and self.discounted_price < self.price:
            return self.discounted_price
        return self.price
    
    @property
    def discount_percentage(self):
        """Calculate discount percentage."""
        if self.discounted_price and self.discounted_price < self.price:
            discount = ((self.price - self.discounted_price) / self.price) * 100
            return int(discount)
        return 0
    
    @property
    def is_in_stock(self):
        return self.stock > 0
    
    @property
    def is_low_stock(self):
        return 0 < self.stock <= self.low_stock_threshold
    
    @property
    def is_new(self):
        """Product is new if created within last 30 days."""
        return (timezone.now() - self.created_at).days <= 30
    
    def get_specifications_dict(self):
        """Parse specifications text into dictionary."""
        specs = {}
        if self.specifications:
            for line in self.specifications.strip().split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    specs[key.strip()] = value.strip()
        return specs
    
    def get_average_rating(self):
        """Calculate average rating from reviews."""
        reviews = self.reviews.all()
        if reviews.exists():
            avg = reviews.aggregate(models.Avg('rating'))['rating__avg']
            return round(avg, 1)
        return 0
    
    def get_rating_count(self):
        return self.reviews.count()
    
    def get_related_products(self, limit=4):
        """Get related products from same category."""
        return Product.objects.filter(
            category=self.category,
            is_active=True
        ).exclude(pk=self.pk)[:limit]
    
    def increment_view_count(self):
        """Increment product view counter."""
        self.view_count += 1
        self.save(update_fields=['view_count'])


class ProductImage(models.Model):
    """
    Additional product images for gallery view.
    """
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(upload_to='products/gallery/')
    alt_text = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.product.name} - Image {self.order}"


class Review(models.Model):
    """
    Product reviews and ratings from customers.
    One review per product per user enforced.
    """
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=100, blank=True)
    comment = models.TextField()
    is_verified_purchase = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['product', 'user']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.product.name} ({self.rating}★)"


class CustomerProfile(models.Model):
    """
    Extended user profile for customer-specific data.
    """
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE,
        related_name='profile'
    )
    phone = models.CharField(max_length=15, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    
    # Default shipping address
    default_address = models.ForeignKey(
        'ShippingAddress',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='default_for'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Profile: {self.user.username}"


class WholesalerProfile(models.Model):
    """
    Profile for B2B/Wholesale customers.
    """
    BUSINESS_TYPES = (
        ('retail', 'Retailer'),
        ('distributor', 'Distributor'),
        ('corporate', 'Corporate'),
        ('other', 'Other'),
    )
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='wholesaler_profile'
    )
    business_name = models.CharField(max_length=100)
    business_ntn = models.CharField(max_length=50, verbose_name="Business NTN", blank=True)
    business_type = models.CharField(max_length=20, choices=BUSINESS_TYPES, default='retail')
    city = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.business_name} ({self.user.username})"


class ShippingAddress(models.Model):
    """
    Customer shipping addresses - multiple addresses per customer.
    """
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        related_name='shipping_addresses'
    )
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    address_line1 = models.CharField(max_length=200)
    address_line2 = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    country = models.CharField(max_length=100, default="India")
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Shipping Addresses"
        ordering = ['-is_default', '-created_at']
    
    def __str__(self):
        return f"{self.full_name}, {self.city}"
    
    def save(self, *args, **kwargs):
        # Ensure only one default address per user
        if self.is_default:
            ShippingAddress.objects.filter(
                user=self.user, 
                is_default=True
            ).update(is_default=False)
        super().save(*args, **kwargs)
    
    def get_full_address(self):
        """Return formatted full address."""
        parts = [
            self.address_line1,
            self.address_line2,
            f"{self.city}, {self.state} - {self.postal_code}",
            self.country
        ]
        return '\n'.join(filter(None, parts))


class Wishlist(models.Model):
    """
    Customer wishlist items.
    """
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        related_name='wishlist'
    )
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE,
        related_name='wishlisted_by'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'product']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.product.name}"


class Coupon(models.Model):
    """
    Discount coupons with percentage/fixed discounts.
    Supports expiry dates and minimum cart value requirements.
    """
    DISCOUNT_TYPES = (
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    )
    
    code = models.CharField(max_length=50, unique=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPES)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_cart_value = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0
    )
    max_discount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Maximum discount amount (for percentage coupons)"
    )
    
    usage_limit = models.PositiveIntegerField(
        null=True, 
        blank=True,
        help_text="Total number of times this coupon can be used"
    )
    usage_count = models.PositiveIntegerField(default=0)
    
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.code
    
    @property
    def is_valid(self):
        """Check if coupon is currently valid."""
        now = timezone.now()
        if not self.is_active:
            return False
        if now < self.valid_from or now > self.valid_until:
            return False
        if self.usage_limit and self.usage_count >= self.usage_limit:
            return False
        return True
    
    def calculate_discount(self, cart_total):
        """Calculate discount amount for given cart total."""
        if cart_total < self.min_cart_value:
            return Decimal('0.00')
        
        if self.discount_type == 'percentage':
            discount = (cart_total * self.discount_value) / 100
            if self.max_discount:
                discount = min(discount, self.max_discount)
        else:
            discount = min(self.discount_value, cart_total)
        
        return discount
    
    def validate_for_cart(self, cart_total):
        """Validate coupon for cart and return (is_valid, message)."""
        if not self.is_active:
            return False, "This coupon is no longer active."
        
        now = timezone.now()
        if now < self.valid_from:
            return False, "This coupon is not yet valid."
        
        if now > self.valid_until:
            return False, "This coupon has expired."
        
        if self.usage_limit and self.usage_count >= self.usage_limit:
            return False, "This coupon has reached its usage limit."
        
        if cart_total < self.min_cart_value:
            return False, f"Minimum cart value of ₹{self.min_cart_value} required."
        
        return True, "Coupon applied successfully!"


class Order(models.Model):
    """
    Customer orders with complete order lifecycle tracking.
    """
    ORDER_STATUS = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    )
    
    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    
    # Order Identification
    order_number = models.CharField(max_length=20, unique=True, editable=False)
    tracking_number = models.CharField(
        max_length=30, 
        unique=True, 
        editable=False,
        null=True,
        blank=True
    )
    
    # Customer Info
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders'
    )
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    
    # Shipping Address (stored as text for historical record)
    shipping_name = models.CharField(max_length=100)
    shipping_address = models.TextField()
    shipping_city = models.CharField(max_length=100)
    shipping_state = models.CharField(max_length=100)
    shipping_postal_code = models.CharField(max_length=10)
    shipping_country = models.CharField(max_length=100, default="India")
    
    # Shipping Method
    shipping_method = models.ForeignKey(
        ShippingMethod,
        on_delete=models.SET_NULL,
        null=True
    )
    
    # Order Amounts
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Coupon
    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    coupon_code = models.CharField(max_length=50, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, 
        choices=ORDER_STATUS, 
        default='pending'
    )
    payment_status = models.CharField(
        max_length=20, 
        choices=PAYMENT_STATUS, 
        default='pending'
    )
    
    # Payment Info
    payment_method = models.CharField(max_length=50, default='gopayfast')
    payment_id = models.CharField(max_length=100, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    
    # Notes
    customer_notes = models.TextField(blank=True)
    admin_notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.order_number}"
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self.generate_order_number()
        super().save(*args, **kwargs)
    
    def generate_order_number(self):
        """Generate unique order number with date prefix."""
        date_str = timezone.now().strftime('%Y%m%d')
        unique_id = uuid.uuid4().hex[:6].upper()
        return f"ORD-{date_str}-{unique_id}"
    
    def generate_tracking_number(self):
        """Generate tracking number when order is shipped."""
        if not self.tracking_number:
            unique_id = uuid.uuid4().hex[:10].upper()
            self.tracking_number = f"TRK{unique_id}"
            self.save(update_fields=['tracking_number'])
        return self.tracking_number
    
    def get_absolute_url(self):
        return reverse('customers:order_detail', kwargs={'order_number': self.order_number})
    
    def get_status_display_class(self):
        """Return CSS class for status display."""
        status_classes = {
            'pending': 'status-pending',
            'confirmed': 'status-confirmed',
            'processing': 'status-processing',
            'shipped': 'status-shipped',
            'out_for_delivery': 'status-delivery',
            'delivered': 'status-delivered',
            'cancelled': 'status-cancelled',
            'refunded': 'status-refunded',
        }
        return status_classes.get(self.status, '')
    
    def get_shipping_address_formatted(self):
        """Return formatted shipping address."""
        return f"{self.shipping_name}\n{self.shipping_address}\n{self.shipping_city}, {self.shipping_state} - {self.shipping_postal_code}\n{self.shipping_country}"


class OrderItem(models.Model):
    """
    Individual items within an order.
    Stores product details at time of purchase for historical accuracy.
    """
    order = models.ForeignKey(
        Order, 
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True
    )
    
    # Stored product details (for historical record)
    product_name = models.CharField(max_length=200)
    product_sku = models.CharField(max_length=50)
    product_image = models.CharField(max_length=500, blank=True)
    
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        ordering = ['id']
    
    def __str__(self):
        return f"{self.product_name} x {self.quantity}"
    
    def save(self, *args, **kwargs):
        self.total_price = self.unit_price * self.quantity
        super().save(*args, **kwargs)


class OrderStatusHistory(models.Model):
    """
    Track order status changes for timeline display.
    """
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='status_history'
    )
    status = models.CharField(max_length=20, choices=Order.ORDER_STATUS)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Order Status Histories"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.order.order_number} - {self.status}"


class PaymentTransaction(models.Model):
    """
    Track payment gateway transactions.
    """
    TRANSACTION_TYPES = (
        ('payment', 'Payment'),
        ('refund', 'Refund'),
    )
    
    order = models.ForeignKey(
        Order, 
        on_delete=models.CASCADE,
        related_name='transactions'
    )
    transaction_id = models.CharField(max_length=100, unique=True)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20)
    gateway_response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.transaction_id


class Banner(models.Model):
    """
    Hero carousel banners for homepage.
    """
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    image = models.ImageField(upload_to='banners/')
    link = models.CharField(
        max_length=200, 
        blank=True, 
        help_text="URL or relative path (e.g., /products/)"
    )
    button_text = models.CharField(max_length=50, default="Shop Now")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']

    def __str__(self):
        return self.title


class ContactMessage(models.Model):
    """
    Model to store contact form submissions.
    """
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.subject}"