from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static 
from home import views 

urlpatterns = [
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/dashboard/export/', views.export_revenue_excel, name='export_revenue_excel'),
    path('admin/', admin.site.urls),
    path('', views.get_home, name='home'),
    path('products/', views.product_page, name='products'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('contact/', views.contact_page, name='contact'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('remove-from-cart/<int:cart_item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('checkout/', views.checkout, name='checkout'),
    path('payment/', views.payment_view, name='payment'),
    path('order-success/<int:order_id>/', views.order_success_view, name='ordersuccess'),
    path('my-orders/', views.my_orders_view, name='my_orders'),
    path('cart/update/<int:item_id>/<str:action>/', views.update_cart_quantity, name='update_cart_quantity'),
    path('category/<int:category_id>/', views.product_page, name='category_products'),
    path('product/<int:product_id>/review/', views.add_review, name='add_review'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)