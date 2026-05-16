# customers/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.contrib.admin.sites import site as admin_site
from django.template.response import TemplateResponse
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q, Avg, Count, F
from django.views.decorators.http import require_POST, require_GET
from django.utils import timezone
from django.urls import reverse
from decimal import Decimal
import json
import uuid

from .models import (
    Category, Product, ProductImage, Review, 
    ShippingAddress, Wishlist, Coupon, Order, OrderItem,
    OrderStatusHistory, PaymentTransaction, ShippingMethod,
    SiteSettings, CustomerProfile, Banner, ContactMessage
)
from .forms import (
    CustomUserCreationForm, CustomAuthenticationForm,
    ShippingAddressForm, GuestCheckoutForm, ReviewForm,
    CouponForm, ProductSearchForm, CustomerProfileForm, ContactForm
)
from .utils import Cart, RecentlyViewed
from .decorators import cart_not_empty, order_belongs_to_user
from django.shortcuts import redirect
from django.conf import settings

# ============================================
# ADMIN VIEWS
# ============================================
@staff_member_required
def admin_dashboard(request):
    """
    Staff-only analytics dashboard with full admin context for sidebar.
    """
    # Get admin site context for sidebar navigation
    context = {
        **admin_site.each_context(request),
        'page_title': 'Admin Dashboard',
        'title': 'Dashboard',
        'has_permission': True,
    }
    return TemplateResponse(request, 'admin/dashboard.html', context)


# ============================================
# HOME & GENERAL VIEWS
# ============================================

def home(request):
    """
    Homepage with featured products, categories, and promotions.
    """
    # Featured categories
    featured_categories = Category.objects.filter(
        is_active=True,
        is_featured=True,
        parent__isnull=True
    )[:4]
    
    # Featured products
    featured_products = Product.objects.filter(
        is_active=True,
        is_featured=True
    ).select_related('category')[:4]
    
    # New arrivals (last 30 days)
    new_arrivals = Product.objects.filter(
        is_active=True,
        created_at__gte=timezone.now() - timezone.timedelta(days=30)
    ).order_by('-created_at')[:4]
    
    # Best sellers
    best_sellers = Product.objects.filter(
        is_active=True
    ).order_by('-sales_count')[:4]
    
    # On sale products
    sale_products = Product.objects.filter(
        is_active=True,
        discounted_price__isnull=False,
        discounted_price__lt=F('price')
    )[:4]
    
    # Banners for Hero Carousel
    banners = Banner.objects.filter(is_active=True).order_by('order', '-created_at')
    
    context = {
        'featured_categories': featured_categories,
        'featured_products': featured_products,
        'new_arrivals': new_arrivals,
        'best_sellers': best_sellers,
        'sale_products': sale_products,
        'banners': banners,
        'page_title': 'Home',
    }
    return render(request, 'home.html', context)


def custom_404(request, exception):
    """Custom 404 error page."""
    return render(request, '404.html', status=404)


def custom_500(request):
    """Custom 500 error page."""
    return render(request, '500.html', status=500)


# ============================================
# AUTHENTICATION VIEWS
# ============================================

from .forms import CustomUserCreationForm, WholesalerRegistrationForm
from affiliates.forms import AffiliateUserRegistrationForm

def register_view(request):
    """
    Unified User registration (Customer, Wholesaler, Affiliate).
    """
    if request.user.is_authenticated:
        messages.info(request, "You are already logged in.")
        return redirect('customers:home')
    
    # Initialize forms
    customer_form = CustomUserCreationForm()
    wholesaler_form = WholesalerRegistrationForm()
    affiliate_form = AffiliateUserRegistrationForm()
    
    active_tab = request.GET.get('tab', 'customer')
    if active_tab not in ['customer', 'wholesaler', 'affiliate']:
        active_tab = 'customer'

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        
        if form_type == 'customer':
            customer_form = CustomUserCreationForm(request.POST)
            if customer_form.is_valid():
                user = customer_form.save()
                CustomerProfile.objects.create(user=user)
                login(request, user)
                messages.success(request, f"Welcome, {user.first_name}! Your account has been created.")
                return redirect(request.GET.get('next', 'customers:dashboard'))
            active_tab = 'customer'
            
        elif form_type == 'wholesaler':
            wholesaler_form = WholesalerRegistrationForm(request.POST)
            if wholesaler_form.is_valid():
                user = wholesaler_form.save()
                # WholesalerProfile is created in form.save()
                login(request, user)
                messages.success(request, f"Welcome, {user.first_name}! Your wholesaler account has been created.")
                return redirect(request.GET.get('next', 'customers:dashboard'))
            active_tab = 'wholesaler'
            
        elif form_type == 'affiliate':
            affiliate_form = AffiliateUserRegistrationForm(request.POST)
            if affiliate_form.is_valid():
                user = affiliate_form.save()
                # AffiliateProfile and User created in form.save()
                login(request, user)
                messages.success(request, f"Welcome, {user.first_name}! Your affiliate account has been created.")
                return redirect('affiliates:dashboard') # Redirect to affiliate dashboard if exists, else customer dashboard
            active_tab = 'affiliate'
    
    context = {
        'customer_form': customer_form,
        'wholesaler_form': wholesaler_form,
        'affiliate_form': affiliate_form,
        'active_tab': active_tab,
        'page_title': 'Create Account',
    }
    return render(request, 'customers/register.html', context)


def login_view(request):
    """
    User login with remember me functionality.
    """
    if request.user.is_authenticated:
        messages.info(request, "You are already logged in.")
        if request.user.is_staff or request.user.is_superuser:
            return redirect('admin_dashboard')
        return redirect('customers:home')
    
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            # Remember me functionality
            if not request.POST.get('remember_me'):
                request.session.set_expiry(0)
            
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            
            # Redirect staff/superusers to dashboard
            if user.is_staff or user.is_superuser:
                return redirect('admin_dashboard')

            # Redirect approved affiliates to affiliate dashboard
            try:
                affiliate_profile = user.affiliate_profile
                if affiliate_profile.status == 'approved':
                    return redirect('affiliates:dashboard')
            except Exception:
                pass
                
            # Redirect to next URL or home for regular users
            next_url = request.GET.get('next', 'customers:home')
            return redirect(next_url)
    else:
        form = CustomAuthenticationForm()
    
    context = {
        'form': form,
        'page_title': 'Login',
    }
    return render(request, 'customers/login.html', context)


def logout_view(request):
    """
    User logout.
    """
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('customers:home')


# ============================================
# CATEGORY VIEWS
# ============================================

def category_list(request):
    """
    Display all parent categories.
    """
    categories = Category.objects.filter(
        is_active=True,
        parent__isnull=True
    ).prefetch_related('subcategories').order_by('order', 'name')
    
    context = {
        'categories': categories,
        'page_title': 'All Categories',
        'breadcrumbs': [
            {'name': 'Home', 'url': '/'},
            {'name': 'Categories', 'url': None},
        ],
    }
    return render(request, 'products/category_list.html', context)


def category_products(request, slug):
    """
    Display products in a specific category with filtering and sorting.
    """
    category = get_object_or_404(Category, slug=slug, is_active=True)
    
    # Get all subcategories for filtering
    all_categories = [category] + category.get_all_subcategories()
    
    # Base queryset
    products = Product.objects.filter(
        category__in=all_categories,
        is_active=True
    ).select_related('category').prefetch_related('labels')
    
    # Apply filters
    products = apply_product_filters(request, products)
    
    # Pagination
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)
    
    # Build breadcrumbs
    breadcrumbs = [{'name': 'Home', 'url': '/'}]
    for bc in category.get_breadcrumbs():
        breadcrumbs.append({
            'name': bc.name,
            'url': bc.get_absolute_url() if bc != category else None
        })
    
    # Get subcategories for sidebar
    subcategories = category.subcategories.filter(is_active=True)
    
    context = {
        'category': category,
        'subcategories': subcategories,
        'products': products,
        'breadcrumbs': breadcrumbs,
        'page_title': category.meta_title or category.name,
        'meta_description': category.meta_description or category.description,
        'total_products': paginator.count,
    }
    
    # Check if HTMX request
    if request.headers.get('HX-Request'):
        return render(request, 'products/partials/product_grid.html', context)
    
    return render(request, 'products/product_list.html', context)


# ============================================
# PRODUCT VIEWS
# ============================================

def product_list(request):
    """
    Display all products with search, filtering, and sorting.
    """
    products = Product.objects.filter(
        is_active=True
    ).select_related('category').prefetch_related('labels')
    
    # Search
    search_query = request.GET.get('q', '').strip()
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(short_description__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(sku__icontains=search_query)
        )
    
    # Apply filters
    products = apply_product_filters(request, products)
    
    # Pagination
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)
    
    # Get top-level categories for sidebar
    subcategories = Category.objects.filter(parent__isnull=True, is_active=True)

    context = {
        'products': products,
        'search_query': search_query,
        'page_title': f'Search: {search_query}' if search_query else 'All Products',
        'subcategories': subcategories,
        'breadcrumbs': [
            {'name': 'Home', 'url': '/'},
            {'name': 'Products', 'url': None},
        ],
        'total_products': paginator.count,
    }
    
    # Check if HTMX request
    if request.headers.get('HX-Request'):
        return render(request, 'products/partials/product_grid.html', context)
    
    return render(request, 'products/product_list.html', context)


def apply_product_filters(request, queryset):
    """
    Helper function to apply filters and sorting to product queryset.
    """
    # Category filter
    category_slug = request.GET.get('category')
    if category_slug:
        queryset = queryset.filter(category__slug=category_slug)
    
    # Price range filter
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    
    if min_price:
        try:
            queryset = queryset.filter(
                Q(discounted_price__gte=min_price) | 
                Q(discounted_price__isnull=True, price__gte=min_price)
            )
        except ValueError:
            pass
    
    if max_price:
        try:
            queryset = queryset.filter(
                Q(discounted_price__lte=max_price) | 
                Q(discounted_price__isnull=True, price__lte=max_price)
            )
        except ValueError:
            pass
    
    # Rating filter
    min_rating = request.GET.get('rating')
    if min_rating:
        try:
            queryset = queryset.annotate(
                avg_rating=Avg('reviews__rating')
            ).filter(avg_rating__gte=int(min_rating))
        except ValueError:
            pass
    
    # Stock filter
    in_stock = request.GET.get('in_stock')
    if in_stock == '1':
        queryset = queryset.filter(stock__gt=0)
    
    # Sorting
    sort = request.GET.get('sort', '')
    if sort == 'price_low':
        queryset = queryset.order_by(
            F('discounted_price').asc(nulls_last=True),
            'price'
        )
    elif sort == 'price_high':
        queryset = queryset.order_by(
            F('discounted_price').desc(nulls_first=True),
            '-price'
        )
    elif sort == 'newest':
        queryset = queryset.order_by('-created_at')
    elif sort == 'popular':
        queryset = queryset.order_by('-sales_count')
    elif sort == 'rating':
        queryset = queryset.annotate(
            avg_rating=Avg('reviews__rating')
        ).order_by(F('avg_rating').desc(nulls_last=True))
    
    return queryset


def product_detail(request, slug):
    """
    Display single product with details, images, reviews, and related products.
    """
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related(
            'images', 'labels', 'reviews__user'
        ),
        slug=slug,
        is_active=True
    )
    
    # Increment view count
    product.increment_view_count()
    
    # Add to recently viewed
    recently_viewed = RecentlyViewed(request)
    recently_viewed.add(product.id)
    
    # Get product images
    images = list(product.images.all())
    if product.image:
        images.insert(0, product)  # Add main image first
    
    # Get reviews with pagination
    reviews = product.reviews.filter(is_approved=True).select_related('user')
    reviews_paginator = Paginator(reviews, 5)
    reviews_page = request.GET.get('reviews_page', 1)
    
    try:
        reviews = reviews_paginator.page(reviews_page)
    except (PageNotAnInteger, EmptyPage):
        reviews = reviews_paginator.page(1)
    
    # Rating distribution
    rating_distribution = product.reviews.filter(
        is_approved=True
    ).values('rating').annotate(
        count=Count('id')
    ).order_by('-rating')
    
    rating_stats = {i: 0 for i in range(1, 6)}
    for item in rating_distribution:
        rating_stats[item['rating']] = item['count']
    
    # Check if user can review
    can_review = False
    user_review = None
    if request.user.is_authenticated:
        user_review = Review.objects.filter(
            product=product,
            user=request.user
        ).first()
        
        # User can review if they haven't already and have purchased the product
        if not user_review:
            has_purchased = OrderItem.objects.filter(
                order__user=request.user,
                product=product,
                order__payment_status='paid'
            ).exists()
            can_review = has_purchased
    
    # Related products
    related_products = product.get_related_products(limit=4)
    
    # Recently viewed (excluding current product)
    recently_viewed_products = recently_viewed.get_products(exclude_id=product.id)[:4]
    
    # Check if in wishlist
    in_wishlist = False
    if request.user.is_authenticated:
        in_wishlist = Wishlist.objects.filter(
            user=request.user,
            product=product
        ).exists()
    
    # Build breadcrumbs
    breadcrumbs = [{'name': 'Home', 'url': '/'}]
    if product.category:
        for bc in product.category.get_breadcrumbs():
            breadcrumbs.append({
                'name': bc.name,
                'url': bc.get_absolute_url()
            })
    breadcrumbs.append({'name': product.name, 'url': None})
    
    context = {
        'product': product,
        'images': images,
        'reviews': reviews,
        'rating_stats': rating_stats,
        'can_review': can_review,
        'user_review': user_review,
        'review_form': ReviewForm(),
        'related_products': related_products,
        'recently_viewed': recently_viewed_products,
        'in_wishlist': in_wishlist,
        'breadcrumbs': breadcrumbs,
        'page_title': product.meta_title or product.name,
        'meta_description': product.meta_description or product.short_description,
    }
    
    return render(request, 'products/product_detail.html', context)


def search_suggestions(request):
    """
    HTMX endpoint for live search suggestions.
    """
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return HttpResponse('')
    
    products = Product.objects.filter(
        is_active=True
    ).filter(
        Q(name__icontains=query) |
        Q(sku__icontains=query)
    )[:5]
    
    categories = Category.objects.filter(
        is_active=True,
        name__icontains=query
    )[:3]
    
    context = {
        'products': products,
        'categories': categories,
        'query': query,
    }
    
    return render(request, 'products/partials/search_suggestions.html', context)


# ============================================
# CART VIEWS
# ============================================

def cart_view(request):
    """
    Display shopping cart page.
    """
    cart = Cart(request)
    cart_items = cart.get_cart_items_with_products()
    
    # Get available shipping methods
    shipping_methods = ShippingMethod.objects.filter(is_active=True)
    
    context = {
        'cart_items': cart_items,
        'cart_summary': cart.get_summary(),
        'shipping_methods': shipping_methods,
        'page_title': 'Shopping Cart',
        'breadcrumbs': [
            {'name': 'Home', 'url': '/'},
            {'name': 'Cart', 'url': None},
        ],
    }
    return render(request, 'cart/cart.html', context)


@require_POST
def cart_add(request, product_id):
    """
    Add product to cart (HTMX endpoint).
    """
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    # Get quantity from request
    try:
        quantity = int(request.POST.get('quantity', 1))
    except ValueError:
        quantity = 1
    
    # Check stock
    if product.stock < quantity:
        if request.headers.get('HX-Request'):
            return HttpResponse(
                f'<div class="alert alert-error">Only {product.stock} items available</div>',
                status=400
            )
        messages.error(request, f"Only {product.stock} items available.")
        return redirect('customers:product_detail', slug=product.slug)
    
    cart.add(product, quantity=quantity)
    
    # Check if Buy Now
    if request.POST.get('buy_now') == 'true':
        return redirect('customers:checkout')
    
    # HTMX response
    if request.headers.get('HX-Request'):
        context = {
            'cart': cart,
            'cart_items_count': len(cart),
            'message': f'"{product.name}" added to cart',
        }
        response = render(request, 'cart/mini_cart.html', context)
        response['HX-Trigger'] = json.dumps({
            'cartUpdated': {'count': len(cart)},
            'showMessage': {'type': 'success', 'text': f'"{product.name}" added to cart'}
        })
        return response
    
    messages.success(request, f'"{product.name}" added to cart.')
    return redirect('customers:cart')


@require_POST
def cart_update(request, product_id):
    """
    Update cart item quantity (HTMX endpoint).
    """
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    
    try:
        quantity = int(request.POST.get('quantity', 1))
    except ValueError:
        quantity = 1
    
    if quantity > product.stock:
        quantity = product.stock
    
    if quantity > 0:
        cart.add(product, quantity=quantity, override_quantity=True)
    else:
        cart.remove(product)
    
    # HTMX response
    if request.headers.get('HX-Request'):
        cart_items = cart.get_cart_items_with_products()
        context = {
            'cart_items': cart_items,
            'cart_summary': cart.get_summary(),
        }
        # Use OOB response to update both items list and summary
        response = render(request, 'cart/partials/cart_update_response.html', context)
        response['HX-Trigger'] = json.dumps({
            'cartUpdated': {'count': len(cart)}
        })
        return response
    
    return redirect('customers:cart')


@require_POST
def cart_remove(request, product_id):
    """
    Remove item from cart (HTMX endpoint).
    """
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    
    cart.remove(product)
    
    # HTMX response
    if request.headers.get('HX-Request'):
        cart_items = cart.get_cart_items_with_products()
        context = {
            'cart_items': cart_items,
            'cart_summary': cart.get_summary(),
        }
        # Use OOB response to update both items list and summary
        response = render(request, 'cart/partials/cart_update_response.html', context)
        response['HX-Trigger'] = json.dumps({
            'cartUpdated': {'count': len(cart)},
            'showMessage': {'type': 'info', 'text': 'Item removed from cart'}
        })
        return response
    
    messages.info(request, "Item removed from cart.")
    return redirect('customers:cart')


def mini_cart(request):
    """
    Mini cart dropdown content (HTMX endpoint).
    """
    cart = Cart(request)
    context = {
        'cart': cart,
        'cart_items': cart.get_cart_items_with_products()[:3],  # Show only first 3 items
        'cart_items_count': len(cart),
    }
    return render(request, 'cart/mini_cart.html', context)


@require_POST
def set_shipping_method(request):
    """
    Set shipping method (HTMX endpoint).
    """
    cart = Cart(request)
    shipping_method_id = request.POST.get('shipping_method')
    
    if shipping_method_id:
        cart.set_shipping_method(int(shipping_method_id))
    
    if request.headers.get('HX-Request'):
        context = {'cart_summary': cart.get_summary()}
        return render(request, 'cart/partials/cart_summary.html', context)
    
    return redirect('customers:cart')


# ============================================
# COUPON VIEWS
# ============================================

@require_POST
def apply_coupon(request):
    """
    Apply coupon code to cart (HTMX endpoint).
    """
    cart = Cart(request)
    code = request.POST.get('code', '').strip().upper()
    
    try:
        coupon = Coupon.objects.get(code__iexact=code)
        
        # Validate coupon
        is_valid, message = coupon.validate_for_cart(cart.get_total_price())
        
        if is_valid:
            cart.apply_coupon(coupon)
            messages.success(request, message)
        else:
            messages.error(request, message)
            
    except Coupon.DoesNotExist:
        messages.error(request, "Invalid coupon code.")
    
    if request.headers.get('HX-Request'):
        context = {'cart_summary': cart.get_summary()}
        response = render(request, 'cart/partials/cart_summary.html', context)
        return response
    
    return redirect('customers:cart')


@require_POST
def remove_coupon(request):
    """
    Remove applied coupon from cart.
    """
    cart = Cart(request)
    cart.remove_coupon()
    messages.info(request, "Coupon removed.")
    
    if request.headers.get('HX-Request'):
        context = {'cart_summary': cart.get_summary()}
        return render(request, 'cart/partials/cart_summary.html', context)
    
    return redirect('customers:cart')


# ============================================
# CHECKOUT VIEWS
# ============================================

@cart_not_empty
def checkout(request):
    """
    Checkout page with address selection/entry and order summary.
    """
    cart = Cart(request)
    
    # Check if user is authenticated
    if not request.user.is_authenticated:
        messages.error(request, "Please log in to buy items.")
        return redirect('customers:login')
    
    # Check for out of stock items
    if cart.has_out_of_stock_items():
        messages.error(
            request, 
            "Some items in your cart are out of stock. Please update your cart."
        )
        return redirect('customers:cart')
    
    # Initialize variables
    guest_form = None
    address_form = None
    addresses = []
    selected_address = None
    shipping_methods = ShippingMethod.objects.filter(is_active=True)
    
    if request.user.is_authenticated:
        addresses = ShippingAddress.objects.filter(user=request.user)
        selected_address = addresses.filter(is_default=True).first()
        if not selected_address and addresses.exists():
            selected_address = addresses.first()
        # Initialize empty address form for authenticated users
        address_form = ShippingAddressForm()
    else:
        # Initialize empty guest form
        guest_form = GuestCheckoutForm()
    
    # Handle POST request
    if request.method == 'POST':
        # Get shipping info based on user type
        shipping_data = {}
        email = ''
        phone = ''
        valid = False
        
        if request.user.is_authenticated:
            address_id = request.POST.get('address_id')
            
            if address_id == 'new':
                # Create new address
                address_form = ShippingAddressForm(request.POST)
                if address_form.is_valid():
                    address = address_form.save(commit=False)
                    address.user = request.user
                    address.save()
                    
                    email = request.user.email
                    phone = address.phone
                    shipping_data = {
                        'shipping_name': address.full_name,
                        'shipping_address': f"{address.address_line1}\n{address.address_line2}".strip(),
                        'shipping_city': address.city,
                        'shipping_state': address.state,
                        'shipping_postal_code': address.postal_code,
                        'shipping_country': address.country,
                    }
                    valid = True
                else:
                    messages.error(request, "Please correct the address errors.")
            else:
                address = get_object_or_404(
                    ShippingAddress, 
                    id=address_id, 
                    user=request.user
                )
                email = request.user.email
                phone = address.phone
                shipping_data = {
                    'shipping_name': address.full_name,
                    'shipping_address': f"{address.address_line1}\n{address.address_line2}".strip(),
                    'shipping_city': address.city,
                    'shipping_state': address.state,
                    'shipping_postal_code': address.postal_code,
                    'shipping_country': address.country,
                }
                valid = True
        else:
            guest_form = GuestCheckoutForm(request.POST)
            if guest_form.is_valid():
                data = guest_form.cleaned_data
                email = data['email']
                phone = data['phone']
                shipping_data = {
                    'shipping_name': data['full_name'],
                    'shipping_address': f"{data['address_line1']}\n{data.get('address_line2', '')}".strip(),
                    'shipping_city': data['city'],
                    'shipping_state': data['state'],
                    'shipping_postal_code': data['postal_code'],
                    'shipping_country': 'India',
                }
                valid = True
            else:
                messages.error(request, "Please correct the form errors.")

        if valid:
            # Get cart summary
            state = shipping_data['shipping_state']
            summary = cart.get_summary(state=state)
            
            # Get shipping method
            shipping_method_id = request.POST.get('shipping_method')
            if shipping_method_id:
                cart.set_shipping_method(int(shipping_method_id))
                summary = cart.get_summary(state=state)
            
            # Create order
            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                email=email,
                phone=phone,
                **shipping_data,
                shipping_method=cart.get_shipping_method(),
                subtotal=summary['subtotal'],
                shipping_charge=summary['shipping'],
                tax_amount=summary['tax'],
                discount_amount=summary['discount'],
                total_amount=summary['total'],
                coupon=summary['coupon'],
                coupon_code=summary['coupon'].code if summary['coupon'] else '',
                customer_notes=request.POST.get('customer_notes', ''),
            )
            
            # Create order items
            for item in cart.get_cart_items_with_products():
                product = item['product']
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    product_name=product.name,
                    product_sku=product.sku,
                    product_image=product.image.url if product.image else '',
                    quantity=item['quantity'],
                    unit_price=item['price'],
                )
                
                # Update stock
                product.stock -= item['quantity']
                product.sales_count += item['quantity']
                product.save()
            
            # Update coupon usage
            if summary['coupon']:
                summary['coupon'].usage_count += 1
                summary['coupon'].save()
            
            # Add initial status history
            OrderStatusHistory.objects.create(
                order=order,
                status='pending',
                notes='Order placed, awaiting payment'
            )
            
            # Store order in session for guest users
            if not request.user.is_authenticated:
                guest_orders = request.session.get('guest_orders', [])
                guest_orders.append(order.order_number)
                request.session['guest_orders'] = guest_orders
            
            # Clear cart
            cart.clear()
            
            # Redirect to payment
            return redirect('customers:payment_initiate', order_number=order.order_number)
    
    context = {
        'cart': cart,
        'cart_items': cart.get_cart_items_with_products(),
        'cart_summary': cart.get_summary(),
        'addresses': addresses,
        'selected_address': selected_address,
        'guest_form': guest_form,
        'shipping_methods': shipping_methods,
        'address_form': (address_form if address_form else ShippingAddressForm()),
        'page_title': 'Checkout',
        'breadcrumbs': [
            {'name': 'Home', 'url': '/'},
            {'name': 'Cart', 'url': reverse('customers:cart')},
            {'name': 'Checkout', 'url': None},
        ],
    }
    return render(request, 'cart/checkout.html', context)


# ============================================
# PAYMENT VIEWS (GoPayFast Demo)
# ============================================

def payment_initiate(request, order_number):
    """
    Initiate payment with GoPayFast gateway.
    """
    order = get_object_or_404(Order, order_number=order_number)
    
    # Verify order belongs to user or is in session
    if request.user.is_authenticated:
        if order.user and order.user != request.user:
            messages.error(request, "Order not found.")
            return redirect('customers:home')
    else:
        guest_orders = request.session.get('guest_orders', [])
        if order_number not in guest_orders:
            messages.error(request, "Order not found.")
            return redirect('customers:home')
    
    # Check if already paid
    if order.payment_status == 'paid':
        messages.info(request, "This order has already been paid.")
        return redirect('customers:order_success', order_number=order.order_number)
    
    # In demo mode, simulate payment gateway
    from django.conf import settings
    
    if getattr(settings, 'GOPAYFAST_DEMO_MODE', True):
        # Generate payment reference
        payment_ref = f"PAY-{uuid.uuid4().hex[:12].upper()}"
        
        # Check if we should use the "real" Sandbox URL or the internal demo page
        # For this task, we want to integrate with the actual Sandbox URL
        sandbox_url = getattr(settings, 'GOPAYFAST_SANDBOX_URL', None)
        
        if sandbox_url:
            callback_url = request.build_absolute_uri(settings.GOPAYFAST_CALLBACK_URL)
            context = {
                'order': order,
                'merchant_id': settings.GOPAYFAST_MERCHANT_ID,
                'gopayfast_url': sandbox_url,
                'callback_url': callback_url,
                'page_title': 'Redirecting to Payment...',
            }
            return render(request, 'orders/payment_gopayfast.html', context)
        
        # Fallback to internal demo if no sandbox URL (or if specifically requested)
        context = {
            'order': order,
            'payment_ref': payment_ref,
            'page_title': 'Complete Payment',
        }
        return render(request, 'orders/payment_demo.html', context)
    
    # Real payment gateway integration would go here
    # ...
    
    return redirect('customers:order_detail', order_number=order.order_number)


@require_POST
def payment_callback(request):
    """
    Payment gateway callback handler.
    In demo mode, simulates payment success/failure.
    """
    order_number = request.POST.get('order_number')
    payment_status = request.POST.get('status')  # 'success' or 'failed'
    payment_ref = request.POST.get('payment_ref')
    transaction_id = request.POST.get('transaction_id', f"TXN-{uuid.uuid4().hex[:10].upper()}")
    
    try:
        order = Order.objects.get(order_number=order_number)
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect('customers:home')
    
    if payment_status == 'success':
        # Update order
        order.payment_status = 'paid'
        order.status = 'confirmed'
        order.payment_id = transaction_id
        order.payment_reference = payment_ref
        order.paid_at = timezone.now()
        order.save()
        
        # Create payment transaction record
        PaymentTransaction.objects.create(
            order=order,
            transaction_type='payment',
            transaction_id=transaction_id,
            amount=order.total_amount,
            status='success',
            gateway_response=json.dumps({
                'payment_ref': payment_ref,
                'timestamp': timezone.now().isoformat()
            })
        )
        
        # Add status history
        OrderStatusHistory.objects.create(
            order=order,
            status='confirmed',
            notes='Payment received successfully'
        )
        
        return redirect('customers:order_success', order_number=order.order_number)
    else:
        # Payment failed
        order.payment_status = 'failed'
        order.save()
        
        OrderStatusHistory.objects.create(
            order=order,
            status='pending',
            notes='Payment failed'
        )
        
        return redirect('customers:order_failed', order_number=order.order_number)


def order_success(request, order_number):
    """
    Order success page.
    """
    order = get_object_or_404(Order, order_number=order_number)
    
    context = {
        'order': order,
        'page_title': 'Order Confirmed',
    }
    return render(request, 'orders/order_success.html', context)


def order_failed(request, order_number):
    """
    Order payment failed page.
    """
    order = get_object_or_404(Order, order_number=order_number)
    
    context = {
        'order': order,
        'page_title': 'Payment Failed',
    }
    return render(request, 'orders/order_failed.html', context)


# ============================================
# CUSTOMER DASHBOARD VIEWS
# ============================================

@login_required
def dashboard(request):
    """
    Customer dashboard homepage.
    """
    user = request.user
    
    # Recent orders
    recent_orders = Order.objects.filter(
        user=user
    ).order_by('-created_at')[:5]
    
    # Wishlist count
    wishlist_count = Wishlist.objects.filter(user=user).count()
    
    # Order statistics
    total_orders = Order.objects.filter(user=user).count()
    pending_orders = Order.objects.filter(
        user=user, 
        status__in=['pending', 'confirmed', 'processing', 'shipped']
    ).count()
    
    context = {
        'recent_orders': recent_orders,
        'wishlist_count': wishlist_count,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'page_title': 'My Account',
    }
    return render(request, 'customers/dashboard.html', context)


@login_required
def order_history(request):
    """
    Customer order history with filtering.
    """
    orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(orders, 10)
    page = request.GET.get('page')
    
    try:
        orders = paginator.page(page)
    except PageNotAnInteger:
        orders = paginator.page(1)
    except EmptyPage:
        orders = paginator.page(paginator.num_pages)
    
    context = {
        'orders': orders,
        'status_filter': status_filter,
        'status_choices': Order.ORDER_STATUS,
        'page_title': 'Order History',
    }
    return render(request, 'customers/order_history.html', context)


@login_required
@order_belongs_to_user
def order_detail(request, order_number):
    """
    Single order detail view.
    """
    order = get_object_or_404(
        Order.objects.prefetch_related('items', 'status_history'),
        order_number=order_number
    )
    
    context = {
        'order': order,
        'page_title': f'Order #{order.order_number}',
    }
    return render(request, 'customers/order_detail.html', context)


def track_order(request):
    """
    Order tracking page - accessible by anyone with order number.
    """
    order = None
    error = None
    
    if request.method == 'POST' or request.GET.get('order_number'):
        order_number = request.POST.get('order_number') or request.GET.get('order_number')
        email = request.POST.get('email') or request.GET.get('email')
        
        if order_number:
            try:
                order = Order.objects.prefetch_related(
                    'status_history'
                ).get(order_number=order_number.upper())
                
                # Verify email if provided
                if email and order.email.lower() != email.lower():
                    order = None
                    error = "Order not found. Please check your order number and email."
                    
            except Order.DoesNotExist:
                error = "Order not found. Please check your order number."
    
    context = {
        'order': order,
        'error': error,
        'page_title': 'Track Order',
    }
    return render(request, 'orders/track_order.html', context)


# ============================================
# ADDRESS MANAGEMENT VIEWS
# ============================================

@login_required
def address_list(request):
    """
    List customer's saved addresses.
    """
    addresses = ShippingAddress.objects.filter(user=request.user)
    
    context = {
        'addresses': addresses,
        'page_title': 'My Addresses',
    }
    return render(request, 'customers/addresses.html', context)


@login_required
def address_add(request):
    """
    Add new shipping address.
    """
    if request.method == 'POST':
        form = ShippingAddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            address.save()
            messages.success(request, "Address added successfully.")
            
            if request.headers.get('HX-Request'):
                return HttpResponse(
                    status=204,
                    headers={'HX-Redirect': reverse('customers:addresses')}
                )
            return redirect('customers:addresses')
    else:
        form = ShippingAddressForm()
    
    context = {
        'form': form,
        'page_title': 'Add Address',
    }
    
    if request.headers.get('HX-Request'):
        return render(request, 'customers/partials/address_form.html', context)
    
    return render(request, 'customers/address_form.html', context)


@login_required
def address_edit(request, address_id):
    """
    Edit existing shipping address.
    """
    address = get_object_or_404(
        ShippingAddress, 
        id=address_id, 
        user=request.user
    )
    
    if request.method == 'POST':
        form = ShippingAddressForm(request.POST, instance=address)
        if form.is_valid():
            form.save()
            messages.success(request, "Address updated successfully.")
            
            if request.headers.get('HX-Request'):
                return HttpResponse(
                    status=204,
                    headers={'HX-Redirect': reverse('customers:addresses')}
                )
            return redirect('customers:addresses')
    else:
        form = ShippingAddressForm(instance=address)
    
    context = {
        'form': form,
        'address': address,
        'page_title': 'Edit Address',
    }
    
    if request.headers.get('HX-Request'):
        return render(request, 'customers/partials/address_form.html', context)
    
    return render(request, 'customers/address_form.html', context)


@login_required
@require_POST
def address_delete(request, address_id):
    """
    Delete shipping address.
    """
    address = get_object_or_404(
        ShippingAddress, 
        id=address_id, 
        user=request.user
    )
    address.delete()
    messages.success(request, "Address deleted.")
    
    if request.headers.get('HX-Request'):
        return HttpResponse(status=204)
    
    return redirect('customers:addresses')


@login_required
@require_POST
def address_set_default(request, address_id):
    """
    Set address as default.
    """
    address = get_object_or_404(
        ShippingAddress, 
        id=address_id, 
        user=request.user
    )
    address.is_default = True
    address.save()
    messages.success(request, "Default address updated.")
    
    if request.headers.get('HX-Request'):
        return HttpResponse(status=204, headers={
            'HX-Redirect': reverse('customers:addresses')
        })
    
    return redirect('customers:addresses')


# ============================================
# WISHLIST VIEWS
# ============================================

@login_required
def wishlist(request):
    """
    Customer wishlist page.
    """
    wishlist_items = Wishlist.objects.filter(
        user=request.user
    ).select_related('product', 'product__category')
    
    context = {
        'wishlist_items': wishlist_items,
        'page_title': 'My Wishlist',
    }
    return render(request, 'customers/wishlist.html', context)


@login_required
@require_POST
def wishlist_toggle(request, product_id):
    """
    Add/remove product from wishlist (HTMX endpoint).
    """
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )
    
    if not created:
        wishlist_item.delete()
        in_wishlist = False
        message = "Removed from wishlist"
    else:
        in_wishlist = True
        message = "Added to wishlist"
    
    if request.headers.get('HX-Request'):
        context = {
            'product': product,
            'in_wishlist': in_wishlist,
        }
        response = render(request, 'products/partials/wishlist_button.html', context)
        response['HX-Trigger'] = json.dumps({
            'showMessage': {'type': 'success', 'text': message},
            'wishlistUpdated': {'count': request.user.wishlist.count()}
        })
        return response
    
    messages.success(request, message)
    return redirect(request.META.get('HTTP_REFERER', 'customers:wishlist'))


# ============================================
# REVIEW VIEWS
# ============================================

@login_required
@require_POST
def submit_review(request, product_id):
    """
    Submit product review (HTMX endpoint).
    """
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    # Check if user already reviewed
    existing_review = Review.objects.filter(
        product=product,
        user=request.user
    ).first()
    
    if existing_review:
        messages.error(request, "You have already reviewed this product.")
        return redirect('customers:product_detail', slug=product.slug)
    
    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        
        # Check if user has purchased this product
        has_purchased = OrderItem.objects.filter(
            order__user=request.user,
            product=product,
            order__payment_status='paid'
        ).exists()
        review.is_verified_purchase = has_purchased
        
        review.save()
        messages.success(request, "Thank you for your review!")
    else:
        messages.error(request, "Please correct the errors in your review.")
    
    if request.headers.get('HX-Request'):
        reviews = product.reviews.filter(is_approved=True)[:5]
        context = {
            'product': product,
            'reviews': reviews,
            'can_review': False,
            'user_review': review if form.is_valid() else None,
        }
        return render(request, 'products/partials/reviews_list.html', context)
    
    return redirect('customers:product_detail', slug=product.slug)


# ============================================
# PROFILE VIEWS
# ============================================

@login_required
def profile_edit(request):
    """
    Edit customer profile.
    """
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = CustomerProfileForm(
            request.POST, 
            instance=profile,
            user=request.user
        )
        if form.is_valid():
            # Update user fields
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()
            
            # Update profile
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('customers:dashboard')
    else:
        form = CustomerProfileForm(instance=profile, user=request.user)
    
    context = {
        'form': form,
        'page_title': 'Edit Profile',
    }
    return render(request, 'customers/profile_edit.html', context)


# ============================================
# CONTACT VIEWS
# ============================================

def contact_view(request):
    """
    Display contact page and handle form submission.
    """
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Your message has been sent successfully. We will get back to you soon!")
            return redirect('customers:contact')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ContactForm()
    
    context = {
        'form': form,
        'page_title': 'Contact Us',
        'breadcrumbs': [
            {'name': 'Home', 'url': '/'},
            {'name': 'Contact', 'url': None},
        ],
    }
    return render(request, 'customers/contact.html', context)


# ============================================
# SEO VIEWS
# ============================================

def robots_txt(request):
    """
    Generate robots.txt file.
    """
    lines = [
        "User-Agent: *",
        "Allow: /",
        "Disallow: /cart/",
        "Disallow: /checkout/",
        "Disallow: /account/",
        "",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")