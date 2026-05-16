# customers/urls.py

from django.urls import path
from . import views

app_name = 'customers'

urlpatterns = [
    # Home
    path('', views.home, name='home'),
    
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Categories
    path('categories/', views.category_list, name='category_list'),
    path('category/<slug:slug>/', views.category_products, name='category_products'),
    
    # Products
    path('products/', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('search/', views.product_list, name='search'),
    path('search/suggestions/', views.search_suggestions, name='search_suggestions'),
    
    # Cart
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:product_id>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/mini/', views.mini_cart, name='mini_cart'),
    path('cart/shipping/', views.set_shipping_method, name='set_shipping'),
    
    # Coupons
    path('coupon/apply/', views.apply_coupon, name='apply_coupon'),
    path('coupon/remove/', views.remove_coupon, name='remove_coupon'),
    
    # Checkout & Payment
    path('checkout/', views.checkout, name='checkout'),
    path('payment/<str:order_number>/', views.payment_initiate, name='payment_initiate'),
    path('payment/callback/', views.payment_callback, name='payment_callback'),
    path('order/success/<str:order_number>/', views.order_success, name='order_success'),
    path('order/failed/<str:order_number>/', views.order_failed, name='order_failed'),
    
    # Order Tracking
    path('track/', views.track_order, name='track_order'),
    
    # Customer Dashboard
    path('account/', views.dashboard, name='dashboard'),
    path('account/orders/', views.order_history, name='order_history'),
    path('account/orders/<str:order_number>/', views.order_detail, name='order_detail'),
    path('account/profile/', views.profile_edit, name='profile_edit'),
    
    # Addresses
    path('account/addresses/', views.address_list, name='addresses'),
    path('account/addresses/add/', views.address_add, name='address_add'),
    path('account/addresses/<int:address_id>/edit/', views.address_edit, name='address_edit'),
    path('account/addresses/<int:address_id>/delete/', views.address_delete, name='address_delete'),
    path('account/addresses/<int:address_id>/default/', views.address_set_default, name='address_set_default'),
    
    # Wishlist
    path('account/wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/toggle/<int:product_id>/', views.wishlist_toggle, name='wishlist_toggle'),
    
    # Reviews
    path('review/<int:product_id>/', views.submit_review, name='submit_review'),
    
    # Contact
    path('contact/', views.contact_view, name='contact'),
    
    # SEO
    path('robots.txt', views.robots_txt, name='robots_txt'),
]