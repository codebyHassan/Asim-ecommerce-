from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from customers.models import (
    SiteSettings, Category, Product, ProductLabel, ShippingMethod, 
    CustomerProfile, Order, OrderItem, ShippingAddress, Review
)
from decimal import Decimal
import random

class Command(BaseCommand):
    help = 'Populate database with sample data'

    def handle(self, *args, **kwargs):
        self.stdout.write('Populating data...')

        # 1. Create Superuser
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin')
            self.stdout.write('Created superuser: admin/admin')

        # 2. Site Settings
        settings, created = SiteSettings.objects.get_or_create(id=1)
        if created:
            settings.site_name = "TechStyle Store"
            settings.contact_email = "support@techstyle.com"
            settings.save()
            self.stdout.write('Created Site Settings')

        # 3. Shipping Methods
        methods = [
            {'name': 'Standard Shipping', 'base_charge': 50, 'days': 5, 'default': True},
            {'name': 'Express Shipping', 'base_charge': 150, 'days': 2, 'default': False},
        ]
        for m in methods:
            ShippingMethod.objects.get_or_create(
                name=m['name'],
                defaults={
                    'base_charge': m['base_charge'],
                    'min_delivery_days': 1,
                    'max_delivery_days': m['days'],
                    'is_default': m['default']
                }
            )
        self.stdout.write('Created Shipping Methods')

        # 4. Categories
        categories = {
            'Electronics': ['Smartphones', 'Laptops', 'Audio'],
            'Fashion': ['Men', 'Women', 'Accessories'],
            'Home & Living': ['Furniture', 'Decor']
        }
        
        cat_objs = {}
        for parent_name, subs in categories.items():
            parent, _ = Category.objects.get_or_create(name=parent_name)
            cat_objs[parent_name] = parent
            for sub in subs:
                Category.objects.get_or_create(name=sub, parent=parent)
        self.stdout.write('Created Categories')

        # 5. Labels
        labels = ['New Arrival', 'Best Seller', 'Sale']
        label_objs = []
        for l in labels:
            lbl, _ = ProductLabel.objects.get_or_create(name=l, defaults={'color': '#ff0000'})
            label_objs.append(lbl)

        # 6. Products
        products_data = [
            # Electronics
            {'name': 'iPhone 15 Pro', 'cat': 'Smartphones', 'price': 120000},
            {'name': 'Samsung Galaxy S24', 'cat': 'Smartphones', 'price': 105000},
            {'name': 'MacBook Air M3', 'cat': 'Laptops', 'price': 115000},
            {'name': 'Sony WH-1000XM5', 'cat': 'Audio', 'price': 25000},
            # Fashion
            {'name': 'Classic White T-Shirt', 'cat': 'Men', 'price': 999},
            {'name': 'Denim Jacket', 'cat': 'Women', 'price': 2499},
            {'name': 'Leather Wallet', 'cat': 'Accessories', 'price': 1500},
            # Home
            {'name': 'Modern Sofa', 'cat': 'Furniture', 'price': 35000},
        ]

        for p_data in products_data:
            cat = Category.objects.filter(name=p_data['cat']).first()
            if cat:
                prod, created = Product.objects.get_or_create(
                    name=p_data['name'],
                    defaults={
                        'sku': f"SKU-{random.randint(1000, 9999)}",
                        'category': cat,
                        'price': p_data['price'],
                        'stock': random.randint(5, 50),
                        'description': f"This is a premium {p_data['name']}."
                    }
                )
                if created and random.choice([True, False]):
                    prod.labels.add(random.choice(label_objs))
        self.stdout.write('Created Products')

        # 7. Sample Orders
        user, _ = User.objects.get_or_create(username='testuser', email='test@test.com')
        if not user.check_password('testpass'):
            user.set_password('testpass')
            user.save()

        # Create Profile
        CustomerProfile.objects.get_or_create(user=user, defaults={'phone': '9876543210'})

        # Create Address
        ShippingAddress.objects.get_or_create(
            user=user,
            is_default=True,
            defaults={
                'full_name': 'Test User',
                'address_line1': '123 Test St',
                'city': 'Mumbai',
                'state': 'MH',
                'postal_code': '400001',
                'phone': '9876543210'
            }
        )

        # Create Order
        if not Order.objects.filter(user=user).exists():
            order = Order.objects.create(
                user=user,
                email=user.email,
                phone='9876543210',
                shipping_name='Test User',
                shipping_address='123 Test St',
                shipping_city='Mumbai',
                shipping_state='MH',
                shipping_postal_code='400001',
                subtotal=Decimal('5000'),
                total_amount=Decimal('5100'),
                status='processing'
            )
            # Add item
            prod = Product.objects.first()
            OrderItem.objects.create(
                order=order,
                product=prod,
                product_name=prod.name,
                product_sku=prod.sku,
                quantity=1,
                unit_price=prod.price,
                total_price=prod.price
            )
            self.stdout.write('Created Sample Order')

        self.stdout.write(self.style.SUCCESS('Successfully populated database'))
