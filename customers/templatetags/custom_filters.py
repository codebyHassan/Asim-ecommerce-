# customers/templatetags/custom_filters.py

from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def currency(value):
    """
    Format value as Indian Rupee currency.
    """
    try:
        return f"pkr - {value:,.2f}"
    except (ValueError, TypeError):
        return value


@register.filter
def star_rating(rating):
    """
    Generate star rating HTML.
    """
    rating = float(rating) if rating else 0
    full_stars = int(rating)
    half_star = 1 if (rating - full_stars) >= 0.5 else 0
    empty_stars = 5 - full_stars - half_star
    
    html = ''
    html += '★' * full_stars
    html += '½' * half_star  # You can use a half-star icon here
    html += '☆' * empty_stars
    
    return mark_safe(f'<span class="stars">{html}</span>')


@register.filter
def multiply(value, arg):
    """
    Multiply value by argument.
    """
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0


@register.filter
def subtract(value, arg):
    """
    Subtract argument from value.
    """
    try:
        return float(value) - float(arg)
    except (ValueError, TypeError):
        return 0


@register.filter
def percentage_of(value, total):
    """
    Calculate percentage.
    """
    try:
        if float(total) == 0:
            return 0
        return (float(value) / float(total)) * 100
    except (ValueError, TypeError):
        return 0


@register.simple_tag
def query_transform(request, **kwargs):
    """
    Transform current query string with new parameters.
    Useful for pagination with filters.
    """
    updated = request.GET.copy()
    for key, value in kwargs.items():
        if value is not None:
            updated[key] = value
        else:
            updated.pop(key, None)
    return updated.urlencode()


@register.inclusion_tag('pagination.html')
def render_pagination(page_obj, request):
    """
    Render pagination with current query parameters preserved.
    """
    return {
        'page_obj': page_obj,
        'request': request,
    }


@register.filter
def get_item(dictionary, key):
    """
    Get item from dictionary by key.
    """
    return dictionary.get(key)


@register.filter
def split(value, delimiter=','):
    """
    Split string by delimiter.
    """
    return value.split(delimiter)


@register.filter
def get_first_name_or_username(user):
    """
    Get first name if available, else username.
    """
    if hasattr(user, 'first_name') and user.first_name:
        return user.first_name
    return user.username if hasattr(user, 'username') else user