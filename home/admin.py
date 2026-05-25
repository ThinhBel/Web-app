from django.contrib import admin
from django.utils import timezone
from .models import Category, Product, Order, OrderItem, ProductViewLog, UserActivityLog, Cart, UserProfile, ContactMessage, Review
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django.contrib import messages

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'is_hot') 
    list_filter = ('category', 'is_hot') 
    search_fields = ('name',) 
    list_editable = ('price', 'stock', 'is_hot')

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'price')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'phone', 'total_price', 'status', 'payment_status', 'payment_confirmed_at', 'created_at')
    list_filter = ('payment_status', 'status', 'created_at')
    search_fields = ('id', 'full_name', 'phone', 'user__username')
    inlines = [OrderItemInline]
    actions = ['mark_as_paid', 'mark_as_unpaid']

    @admin.action(description='Đánh dấu các đơn đã chọn thành: ĐÃ THANH TOÁN')
    def mark_as_paid(self, request, queryset):
        updated_count = queryset.update(payment_status='PAID', payment_confirmed_at=timezone.now())
        self.message_user(request, f"Thành công: Đã duyệt {updated_count} đơn hàng.")

    @admin.action(description='Đánh dấu các đơn đã chọn thành: CHƯA THANH TOÁN')
    def mark_as_unpaid(self, request, queryset):
        updated_count = queryset.update(payment_status='UNPAID', payment_confirmed_at=None)
        self.message_user(request, f"Thành công: Đã trả {updated_count} đơn hàng về mặc định.")

    def save_model(self, request, obj, form, change):
        if change:  
            orig = Order.objects.get(pk=obj.pk)
            if orig.payment_status != 'PAID' and obj.payment_status == 'PAID':
                obj.payment_confirmed_at = timezone.now()
            elif orig.payment_status == 'PAID' and obj.payment_status != 'PAID':
                obj.payment_confirmed_at = None
        super().save_model(request, obj, form, change)

@admin.register(ProductViewLog)
class ProductViewLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'timestamp')
    list_filter = ('timestamp', 'product')

@admin.register(UserActivityLog)
class UserActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'description', 'ip_address', 'timestamp')
    list_filter = ('action', 'timestamp', 'user')
    search_fields = ('user__username', 'action', 'description')
    readonly_fields = ('user', 'action', 'description', 'ip_address', 'timestamp')
    
    def has_add_permission(self, request):
        return False
    
@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('name', 'email', 'subject', 'message', 'created_at')
    
    def has_add_permission(self, request):
        return False

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('product__name', 'user__username', 'comment')

admin.site.unregister(User)

@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        'username',
        'email',
        'is_active',
        'is_staff',
        'date_joined'
    )

    list_filter = (
        'is_active',
        'is_staff',
        'date_joined'
    )

    search_fields = (
        'username',
        'email'
    )

    def save_model(self, request, obj, form, change):
        if change and obj.pk == request.user.pk and not obj.is_active:
            obj.is_active = True  # Ép lại thành True
            messages.error(request, "Không thể tự khóa tài khoản của chính mình!")
            return 

        super().save_model(request, obj, form, change)

        if change:
            try:
                UserActivityLog.objects.create(
                    user=request.user,
                    action="Cập nhật trạng thái tài khoản",
                    description=f"Admin đã cập nhật tài khoản: {obj.username}"
                )
            except:
                pass

admin.site.register(Category)
admin.site.register(Cart)
admin.site.register(UserProfile)

admin.site.site_header = "HỆ THỐNG QUẢN TRỊ WEB ĐIỆN TỬ"
admin.site.index_title = "Bảng điều khiển | Xem báo cáo thống kê tại: /admin/dashboard/"
admin.site.site_title = "Hệ thống quản lý"