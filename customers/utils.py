# customers/utils.py

from decimal import Decimal
from django.conf import settings
from .models import Product, Coupon, ShippingMethod, SiteSettings, ShippingZone


class Cart:
    """
    Session-based shopping cart implementation.
    Handles add, remove, update operations and price calculations.
    """
    
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            cart = self.session['cart'] = {}
        self.cart = cart
        
        # Store coupon info in session
        self.coupon_id = self.session.get('coupon_id')
        self.shipping_method_id = self.session.get('shipping_method_id')
    
    def add(self, product, quantity=1, override_quantity=False):
        """
        Add product to cart or update quantity.
        """
        product_id = str(product.id)
        
        if product_id not in self.cart:
            self.cart[product_id] = {
                'quantity': 0,
                'price': str(product.current_price)
            }
        
        if override_quantity:
            self.cart[product_id]['quantity'] = quantity
        else:
            self.cart[product_id]['quantity'] += quantity
        
        # Ensure quantity doesn't exceed stock
        if self.cart[product_id]['quantity'] > product.stock:
            self.cart[product_id]['quantity'] = product.stock
        
        # Remove if quantity is 0 or less
        if self.cart[product_id]['quantity'] <= 0:
            del self.cart[product_id]
        
        self.save()
    
    def remove(self, product):
        """
        Remove product from cart.
        """
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()
    
    def save(self):
        """
        Mark session as modified to ensure it's saved.
        """
        self.session.modified = True
    
    def __iter__(self):
        """
        Iterate over cart items and fetch products from database.
        """
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        
        cart = self.cart.copy()
        for product in products:
            cart[str(product.id)]['product'] = product
        
        for item in cart.values():
            if 'product' in item:
                item['price'] = Decimal(item['price'])
                item['total_price'] = item['price'] * item['quantity']
                yield item
    
    def __len__(self):
        """
        Return total number of items in cart.
        """
        return sum(item['quantity'] for item in self.cart.values())
    
    def get_total_price(self):
        """
        Calculate subtotal of all items.
        """
        return sum(
            Decimal(item['price']) * item['quantity'] 
            for item in self.cart.values()
        )
    
    def get_total_weight(self):
        """
        Calculate total weight for shipping calculation.
        """
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        
        total_weight = Decimal('0')
        for product in products:
            quantity = self.cart[str(product.id)]['quantity']
            total_weight += product.weight_kg * quantity
        
        return total_weight
    
    def get_discount(self):
        """
        Calculate discount from applied coupon.
        """
        if self.coupon_id:
            try:
                coupon = Coupon.objects.get(id=self.coupon_id)
                if coupon.is_valid:
                    return coupon.calculate_discount(self.get_total_price())
            except Coupon.DoesNotExist:
                pass
        return Decimal('0')
    
    def get_coupon(self):
        """
        Get applied coupon object.
        """
        if self.coupon_id:
            try:
                return Coupon.objects.get(id=self.coupon_id)
            except Coupon.DoesNotExist:
                pass
        return None
    
    def apply_coupon(self, coupon):
        """
        Apply coupon to cart.
        """
        self.session['coupon_id'] = coupon.id
        self.coupon_id = coupon.id
        self.save()
    
    def remove_coupon(self):
        """
        Remove applied coupon.
        """
        if 'coupon_id' in self.session:
            del self.session['coupon_id']
        self.coupon_id = None
        self.save()
    
    def get_shipping_method(self):
        """
        Get selected shipping method.
        """
        if self.shipping_method_id:
            try:
                return ShippingMethod.objects.get(id=self.shipping_method_id)
            except ShippingMethod.DoesNotExist:
                pass
        # Return default shipping method
        return ShippingMethod.objects.filter(
            is_active=True, 
            is_default=True
        ).first()
    
    def set_shipping_method(self, shipping_method_id):
        """
        Set shipping method.
        """
        self.session['shipping_method_id'] = shipping_method_id
        self.shipping_method_id = shipping_method_id
        self.save()
    
    def get_shipping_charge(self, state=None):
        """
        Calculate shipping charge based on method and zone.
        """
        shipping_method = self.get_shipping_method()
        if not shipping_method:
            return Decimal('0')
        
        subtotal = self.get_total_price()
        weight = self.get_total_weight()
        
        # Base shipping charge
        charge = shipping_method.calculate_charge(
            weight_kg=float(weight),
            cart_total=float(subtotal)
        )
        
        # Add zone-based additional charge if state is provided
        if state:
            try:
                zone = ShippingZone.objects.get(
                    states__icontains=state.lower(),
                    is_serviceable=True
                )
                charge += zone.additional_charge
            except ShippingZone.DoesNotExist:
                pass
        
        return charge
    
    def get_tax_amount(self):
        """
        Calculate tax amount.
        """
        site_settings = SiteSettings.get_settings()
        subtotal = self.get_total_price() - self.get_discount()
        return (subtotal * site_settings.tax_rate) / 100
    
    def get_final_total(self, state=None):
        """
        Calculate final payable amount.
        """
        subtotal = self.get_total_price()
        discount = self.get_discount()
        shipping = self.get_shipping_charge(state)
        tax = self.get_tax_amount()
        
        return subtotal - discount + shipping + tax
    
    def get_summary(self, state=None):
        """
        Get complete cart summary for display.
        """
        return {
            'subtotal': self.get_total_price(),
            'discount': self.get_discount(),
            'coupon': self.get_coupon(),
            'shipping': self.get_shipping_charge(state),
            'shipping_method': self.get_shipping_method(),
            'tax': self.get_tax_amount(),
            'total': self.get_final_total(state),
            'items_count': len(self),
        }
    
    def clear(self):
        """
        Clear the cart.
        """
        self.session['cart'] = {}
        if 'coupon_id' in self.session:
            del self.session['coupon_id']
        if 'shipping_method_id' in self.session:
            del self.session['shipping_method_id']
        self.cart = {}
        self.coupon_id = None
        self.shipping_method_id = None
        self.save()
    
    def is_empty(self):
        """
        Check if cart is empty.
        """
        return len(self.cart) == 0
    
    def has_out_of_stock_items(self):
        """
        Check if any cart items are out of stock.
        """
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        
        for product in products:
            cart_quantity = self.cart[str(product.id)]['quantity']
            if cart_quantity > product.stock:
                return True
        return False
    
    def get_cart_items_with_products(self):
        """
        Get cart items with full product objects.
        """
        items = []
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        product_dict = {str(p.id): p for p in products}
        
        for product_id, item in self.cart.items():
            if product_id in product_dict:
                product = product_dict[product_id]
                items.append({
                    'product': product,
                    'quantity': item['quantity'],
                    'price': Decimal(item['price']),
                    'total_price': Decimal(item['price']) * item['quantity'],
                    'in_stock': product.stock >= item['quantity'],
                    'max_quantity': product.stock,
                })
        return items


class RecentlyViewed:
    """
    Track recently viewed products in session.
    """
    MAX_ITEMS = 10
    
    def __init__(self, request):
        self.session = request.session
        viewed = self.session.get('recently_viewed')
        if not viewed:
            viewed = self.session['recently_viewed'] = []
        self.viewed = viewed
    
    def add(self, product_id):
        """
        Add product to recently viewed.
        """
        product_id = int(product_id)
        
        # Remove if already exists (to move to front)
        if product_id in self.viewed:
            self.viewed.remove(product_id)
        
        # Add to front
        self.viewed.insert(0, product_id)
        
        # Limit to max items
        self.viewed = self.viewed[:self.MAX_ITEMS]
        
        self.session['recently_viewed'] = self.viewed
        self.session.modified = True
    
    def get_products(self, exclude_id=None):
        """
        Get recently viewed products.
        """
        product_ids = [pid for pid in self.viewed if pid != exclude_id]
        products = Product.objects.filter(
            id__in=product_ids,
            is_active=True
        )
        
        # Maintain order
        product_dict = {p.id: p for p in products}
        return [product_dict[pid] for pid in product_ids if pid in product_dict]
    
    def clear(self):
        """
        Clear recently viewed.
        """
        self.session['recently_viewed'] = []
        self.viewed = []
        self.session.modified = True