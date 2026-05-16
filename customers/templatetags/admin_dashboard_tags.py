from django import template
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from datetime import timedelta
from customers.models import Order, Product, CustomerProfile, Category
from django.contrib.auth.models import User, Group

register = template.Library()

@register.simple_tag
def get_admin_stats():
    now = timezone.now()
    
    total_sales = Order.objects.filter(payment_status='paid').aggregate(total=Sum('total_amount'))['total'] or 0
    total_orders = Order.objects.count()
    total_customers = User.objects.count()
    
    if Product.objects.exists():
        low_stock_products = Product.objects.filter(stock__lte=F('low_stock_threshold')).count()
    else:
        low_stock_products = 0
    
    return {
        'total_sales': f"{total_sales:,.2f}",
        'total_orders': total_orders,
        'total_customers': total_customers,
        'low_stock_products': low_stock_products,
    }

@register.simple_tag
def get_sales_trends():
    now = timezone.now()
    trends = []
    for i in range(7, 0, -1):
        date = now - timedelta(days=i)
        sales = Order.objects.filter(payment_status='paid', created_at__date=date.date()).aggregate(total=Sum('total_amount'))['total'] or 0
        trends.append({'date': date.strftime('%b %d'), 'sales': float(sales)})
    return trends

@register.simple_tag
def get_inventory_dist():
    categories = Category.objects.annotate(product_count=Count('products'))
    return [{'name': cat.name, 'count': cat.product_count} for cat in categories]

@register.simple_tag
def get_order_status_stats():
    stats = Order.objects.values('status').annotate(count=Count('id'))
    return {item['status']: item['count'] for item in stats}

@register.simple_tag
def get_recent_users_list(limit=5):
    return User.objects.order_by('-date_joined')[:limit]

@register.simple_tag
def get_recent_groups_list(limit=5):
    return Group.objects.all()[:limit]

@register.simple_tag
def get_recent_orders_list(limit=5):
    return Order.objects.order_by('-created_at')[:limit]
