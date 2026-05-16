# customers/decorators.py

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def cart_not_empty(view_func):
    """
    Decorator to ensure cart is not empty before accessing checkout views.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        from .utils import Cart
        cart = Cart(request)
        
        if cart.is_empty():
            messages.warning(request, "Your cart is empty. Add some products first!")
            return redirect('customers:product_list')
        
        return view_func(request, *args, **kwargs)
    return wrapper


def order_belongs_to_user(view_func):
    """
    Decorator to ensure order belongs to logged-in user or matches session.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        from .models import Order
        
        order_number = kwargs.get('order_number')
        if order_number:
            try:
                order = Order.objects.get(order_number=order_number)
                
                # Check if order belongs to authenticated user
                if request.user.is_authenticated:
                    if order.user != request.user:
                        messages.error(request, "You don't have permission to view this order.")
                        return redirect('customers:order_history')
                else:
                    # For guest orders, check session
                    session_orders = request.session.get('guest_orders', [])
                    if order_number not in session_orders:
                        messages.error(request, "Order not found.")
                        return redirect('customers:home')
                
            except Order.DoesNotExist:
                messages.error(request, "Order not found.")
                return redirect('customers:home')
        
        return view_func(request, *args, **kwargs)
    return wrapper