import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'web.settings')
django.setup()

from home.models import Product 

def delete_test_products():
    test_products = Product.objects.filter(name__contains="Sản phẩm thử nghiệm hiệu năng")
    
    count = test_products.count()
    print(f"Tìm thấy {count} sản phẩm thử nghiệm trong Database.")
    
    if count > 0:
        print("Đang tiến hành xóa...")
        test_products.delete()
        print("--- Đã xóa sạch toàn bộ sản phẩm thử nghiệm thành công! ---")
    else:
        print("Không có sản phẩm thử nghiệm nào để xóa.")

if __name__ == '__main__':
    delete_test_products()