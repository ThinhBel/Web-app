import os
import django
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'web.settings')
django.setup()

from home.models import Product, Category

def seed_products(number_of_items=1000):
    print(f"bắt đầu thêm {number_of_items} sản phẩm vào database...")
    
    category = Category.objects.first()
    if not category:
        category = Category.objects.create(name="Danh mục test")
        
    products_list = []
    for i in range(number_of_items):
        p = Product(
            name=f"Sản phẩm thử nghiệm hiệu năng thứ {i}",
            price=random.randint(100000, 50000000),
            stock=random.randint(10, 500),
            category=category,
            description="sản phẩm test",
            image='default.jpg'
        )
        products_list.append(p)
        
        if len(products_list) == 2000:
            Product.objects.bulk_create(products_list)
            products_list = []
            print(f"Đã thêm thành công")

    if products_list:
        Product.objects.bulk_create(products_list)
        
    print(f"Hoàn thành")

if __name__ == '__main__':
    seed_products(1000)