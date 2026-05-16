# ecommerce/settings.py

from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / '.env')

SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')

DEBUG = os.getenv('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '*').split(',')

INSTALLED_APPS = [
    "unfold",
    "unfold_markdown",
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sitemaps',
    'customers',
    'affiliates',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'affiliates.middleware.ReferralTrackingMiddleware',
]

ROOT_URLCONF = 'ecommerce.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'customers.context_processors.cart_context',
                'customers.context_processors.categories_context',
                'customers.context_processors.site_settings_context',
                'customers.context_processors.wishlist_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'ecommerce.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / os.getenv('DATABASE_NAME', 'db.sqlite3'),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Authentication
LOGIN_URL = 'customers:login'
LOGIN_REDIRECT_URL = 'customers:dashboard'
LOGOUT_REDIRECT_URL = 'customers:home'

# Affiliate Program Settings
AFFILIATE_COMMISSION_RATE = 10  # Default commission percentage
AFFILIATE_COOKIE_DAYS = 30  # Referral cookie duration
AFFILIATE_PAYOUT_DELAY_DAYS = 7  # Days before commission is payable

# Session settings
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
# 30 minutes = 1800 seconds
SESSION_COOKIE_AGE = 1800

# GoPayFast Settings (Demo Mode)
GOPAYFAST_MERCHANT_ID = os.getenv('GOPAYFAST_MERCHANT_ID', 'demo_merchant_id')
GOPAYFAST_SECRET_KEY = os.getenv('GOPAYFAST_SECRET_KEY', 'demo_secret_key')
GOPAYFAST_DEMO_MODE = os.getenv('GOPAYFAST_DEMO_MODE', 'True') == 'True'
GOPAYFAST_SANDBOX_URL = 'https://sandbox.gopayfast.com/payment'
GOPAYFAST_CALLBACK_URL = '/payment/callback/'

# Email Settings (Gmail SMTP)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', 'foransoftwarehouse@gmail.com')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', 'elcd emez stro hlbs')

# Unfold Settings
UNFOLD = {
    "COLORS": {
        "primary": {
            "50": "238 242 255",
            "100": "224 231 255",
            "200": "199 210 254",
            "300": "165 180 252",
            "400": "129 140 248",
            "500": "99 102 241", # Indigo 500
            "600": "79 70 229",
            "700": "67 56 202",
            "800": "55 48 163",
            "900": "49 46 129",
        },
    },
    "SITE_HEADER": "Ecommerce panel",
    "SITE_TITLE": "Ecommerce Admin",
    "INDEX_TITLE": "Ecommerce",
    "SITE_SYMBOL": "speed", # Material Symbol
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "show_on_mobile": True,
        "show_toggle": True,
        "default_open": True,
        "navigation": [
            {
                "title": "Main",
                "items": [
                    {
                        "title": "Dashboard",
                        "icon": "dashboard",
                        "link": "/admin/dashboard/",
                        "permission": lambda request: request.user.is_staff,
                    },
                ],
            },
            {
                "title": "Catalog",
                "items": [
                    {
                        "title": "Products",
                        "icon": "inventory",
                        "link": "/admin/customers/product/",
                    },
                    {
                        "title": "Categories",
                        "icon": "category",
                        "link": "/admin/customers/category/",
                    },
                    {
                        "title": "Product Labels",
                        "icon": "label",
                        "link": "/admin/customers/productlabel/",
                    },
                    {
                        "title": "Reviews",
                        "icon": "reviews",
                        "link": "/admin/customers/review/",
                    },
                ],
            },
            {
                "title": "Sales",
                "items": [
                    {
                        "title": "Orders",
                        "icon": "shopping_cart",
                        "link": "/admin/customers/order/",
                    },
                    {
                        "title": "Coupons",
                        "icon": "confirmation_number",
                        "link": "/admin/customers/coupon/",
                    },
                    {
                        "title": "Transactions",
                        "icon": "receipt_long",
                        "link": "/admin/customers/paymenttransaction/",
                    },
                ],
            },
            {
                "title": "Customers",
                "items": [
                    {
                        "title": "Customer Profiles",
                        "icon": "person",
                        "link": "/admin/customers/customerprofile/",
                    },
                    {
                        "title": "Users",
                        "icon": "manage_accounts",
                        "link": "/admin/auth/user/",
                    },
                    {
                        "title": "Groups",
                        "icon": "groups",
                        "link": "/admin/auth/group/",
                    },
                ],
            },
            {
                "title": "Logistics",
                "items": [
                    {
                        "title": "Shipping Methods",
                        "icon": "local_shipping",
                        "link": "/admin/customers/shippingmethod/",
                    },
                    {
                        "title": "Shipping Zones",
                        "icon": "public",
                        "link": "/admin/customers/shippingzone/",
                    },
                    {
                        "title": "Shipping Addresses",
                        "icon": "home_pin",
                        "link": "/admin/customers/shippingaddress/",
                    },
                ],
            },
            {
                "title": "Configuration",
                "items": [
                    {
                        "title": "Site Settings",
                        "icon": "settings",
                        "link": "/admin/customers/sitesettings/1/change/",
                    },
                    {
                        "title": "Banners",
                        "icon": "view_carousel",
                        "link": "/admin/customers/banner/",
                    },
                ],
            },
        ],
    },
}

