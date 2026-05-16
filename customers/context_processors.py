# customers/context_processors.py

from .models import Category, SiteSettings
from .utils import Cart


def cart_context(request):
    """
    Make cart data available in all templates.
    """
    cart = Cart(request)
    return {
        'cart': cart,
        'cart_items_count': len(cart),
        'cart_total': cart.get_total_price(),
    }


def categories_context(request):
    """
    Make categories available in all templates for navigation.
    """
    categories = Category.objects.filter(
        is_active=True,
        parent__isnull=True  # Only parent categories
    ).prefetch_related('subcategories').order_by('order', 'name')
    
    return {
        'nav_categories': categories,
    }


def site_settings_context(request):
    """
    Make site settings available in all templates.
    """
    settings = SiteSettings.get_settings()
    return {
        'site_settings': settings,
    }


def wishlist_context(request):
    """
    Make wishlist product IDs available in all templates.
    """
    wishlist_product_ids = []
    wishlist_count = 0
    if request.user.is_authenticated:
        wishlist_qs = request.user.wishlist.all()
        wishlist_product_ids = list(wishlist_qs.values_list('product_id', flat=True))
        wishlist_count = len(wishlist_product_ids)
    
    return {
        'wishlist_product_ids': wishlist_product_ids,
        'wishlist_count': wishlist_count,
    }
