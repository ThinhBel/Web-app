from django.db import models
from django.contrib.auth.models import User

class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Tên loại hàng")
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Danh mục"
        verbose_name_plural = "Danh mục"

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="Loại sản phẩm")
    name = models.CharField(max_length=200, verbose_name="Tên sản phẩm")
    price = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Giá bán")
    old_price = models.DecimalField(max_digits=12, decimal_places=0, null=True, blank=True, verbose_name="Giá cũ (Trước khi giảm)")
    image = models.ImageField(upload_to='products/', verbose_name="Ảnh")
    description = models.TextField(blank=True, verbose_name="Mô tả")
    is_hot = models.BooleanField(default=False, verbose_name="Sản phẩm HOT")
    is_active = models.BooleanField(default=True, verbose_name="Trạng thái hiển thị")
    stock = models.IntegerField(default=0, verbose_name="Số lượng tồn kho")

    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Sản phẩm"
        verbose_name_plural = "Sản phẩm"
    
    
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15, default="Chưa cập nhật")
    gender = models.CharField(max_length=10, choices=[('Nam', 'Nam'), ('Nữ', 'Nữ'), ('Khác', 'Khác')], default='Nam')
    birth_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.user.username
    
    class Meta:
        verbose_name = "Hồ sơ người dùng"
        verbose_name_plural = "Hồ sơ người dùng"

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Khách hàng")
    full_name = models.CharField(max_length=100, verbose_name="Họ tên người nhận")
    phone = models.CharField(max_length=15, verbose_name="Số điện thoại nhận hàng")
    
    province = models.CharField(max_length=100, verbose_name="Tỉnh/Thành phố")
    district = models.CharField(max_length=100, verbose_name="Quận/Huyện")
    ward = models.CharField(max_length=100, verbose_name="Phường/Xã")
    address_detail = models.CharField(max_length=255, verbose_name="Số nhà, tên đường")
    
    total_price = models.DecimalField(max_digits=12, decimal_places=0)
    status = models.CharField(max_length=20, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    payment_status = models.CharField(
        max_length=20, 
        choices=[
            ('UNPAID', 'Chưa thanh toán'), 
            ('PENDING_CHECK', 'Chờ Admin xác nhận'), 
            ('PAID', 'Đã thanh toán')
        ], 
        default='UNPAID',
        verbose_name="Trạng thái thanh toán"
    )
    payment_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name="Thời điểm bấm xác nhận")

    def __str__(self):
        return f"Đơn hàng #{self.id} - {self.user.username}"
    
    class Meta:
        verbose_name = "Đơn hàng"
        verbose_name_plural = "Đơn hàng"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    price = models.DecimalField(max_digits=12, decimal_places=0)

    def __str__(self):
        return f"{self.product.name} (x{self.quantity})"

class ProductViewLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        user_display = self.user.username if self.user else "Ẩn danh"
        return f"{user_display} xem {self.product.name} lúc {self.timestamp.strftime('%H:%M %d/%m')}"
    
    class Meta:
        verbose_name = "Lịch sử xem sản phẩm"
        verbose_name_plural = "Lịch sử xem sản phẩm"

class UserActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Người dùng")
    action = models.CharField(max_length=255, verbose_name="Hành động")
    description = models.TextField(verbose_name="Mô tả chi tiết")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="Địa chỉ IP")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Thời gian")

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Nhật ký hoạt động"
        verbose_name_plural = "Nhật ký hoạt động"

    def __str__(self):
        user_display = self.user.username if self.user else "Ẩn danh"
        return f"{user_display} - {self.action} - {self.timestamp.strftime('%H:%M %d/%m')}"

def log_user_activity(request, action, description):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
        
    UserActivityLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        description=description,
        ip_address=ip
    )

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"Giỏ hàng của {self.user.username}: {self.product.name}"
    
    class Meta:
        verbose_name = "Giỏ hàng"
        verbose_name_plural = "Giỏ hàng"

class ContactMessage(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Người gửi"
    )

    name = models.CharField(max_length=100, verbose_name="Họ và tên")
    email = models.EmailField(verbose_name="Email người gửi")
    subject = models.CharField(max_length=200, verbose_name="Tiêu đề")
    message = models.TextField(verbose_name="Nội dung lời nhắn")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày gửi")

    class Meta:
        verbose_name = "Tin nhắn liên hệ"
        verbose_name_plural = "Danh sách tin nhắn liên hệ"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.subject}"
    
class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.IntegerField(default=5)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.product.name} - {self.rating} Sao"
    
    class Meta:
        verbose_name = "Đánh giá sản phẩm"
        verbose_name_plural = "Đánh giá sản phẩm"