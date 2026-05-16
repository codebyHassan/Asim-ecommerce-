import os
import urllib.request
from django.core.management.base import BaseCommand
from django.core.files import File
from django.conf import settings
from customers.models import Product, Category
from django.utils.text import slugify

class Command(BaseCommand):
    help = 'Downloads images for products and categories from LoremFlickr'

    def handle(self, *args, **options):
        self.stdout.write('Starting image download...')

        # Ensure media directories exist
        os.makedirs(os.path.join(settings.MEDIA_ROOT, 'products'), exist_ok=True)
        os.makedirs(os.path.join(settings.MEDIA_ROOT, 'categories'), exist_ok=True)
        
        # Ensure static directory exists for hero image
        static_img_dir = os.path.join(settings.BASE_DIR, 'ecommerce_project', 'static', 'images')
        os.makedirs(static_img_dir, exist_ok=True)

        # Download Hero Image
        hero_path = os.path.join(static_img_dir, 'hero-banner.jpg')
        if not os.path.exists(hero_path):
            self.stdout.write('Downloading hero banner...')
            try:
                # Shopping/Ecommerce themed hero
                url = "https://loremflickr.com/1920/600/shopping,store/all" 
                urllib.request.urlretrieve(url, hero_path)
                self.stdout.write(self.style.SUCCESS('Hero banner downloaded.'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Failed to download hero banner: {e}'))

        # Products
        products = Product.objects.all()
        for product in products:
            if not product.image:
                self.stdout.write(f'Downloading image for {product.name}...')
                try:
                    # Construct keywords based on category and name
                    keywords = f"{product.category.name},{product.name.split()[0]}"
                    url = f"https://loremflickr.com/800/800/{slugify(keywords).replace('-', ',')}/all"
                    
                    temp_path = os.path.join(settings.MEDIA_ROOT, 'products', f'temp_{product.id}.jpg')
                    urllib.request.urlretrieve(url, temp_path)
                    
                    with open(temp_path, 'rb') as f:
                        product.image.save(f"{product.slug}.jpg", File(f), save=True)
                    
                    # Clean up temp file
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                        
                    self.stdout.write(self.style.SUCCESS(f'Successfully updated image for {product.name}'))
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to download image for {product.name}: {e}'))

        # Categories
        categories = Category.objects.all()
        for category in categories:
            if not category.image:
                self.stdout.write(f'Downloading image for category {category.name}...')
                try:
                    keywords = category.name
                    url = f"https://loremflickr.com/800/400/{slugify(keywords).replace('-', ',')}/all"
                    
                    temp_path = os.path.join(settings.MEDIA_ROOT, 'categories', f'temp_{category.id}.jpg')
                    urllib.request.urlretrieve(url, temp_path)
                    
                    with open(temp_path, 'rb') as f:
                        category.image.save(f"{category.slug}.jpg", File(f), save=True)
                    
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                        
                    self.stdout.write(self.style.SUCCESS(f'Successfully updated image for {category.name}'))
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to download image for {category.name}: {e}'))

        self.stdout.write(self.style.SUCCESS('Image download complete.'))
