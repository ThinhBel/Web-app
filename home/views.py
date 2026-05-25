from django.shortcuts import render, redirect, get_object_or_404
from .models import Product, Category, UserProfile, Cart, ProductViewLog, Order, OrderItem, log_user_activity, ContactMessage, Review
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.http import JsonResponse
from django.db.models import Count, Q, Sum, F, ExpressionWrapper, DecimalField
import json
from django.contrib.admin.views.decorators import staff_member_required
from datetime import timedelta
from openpyxl.utils import get_column_letter
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from django.http import HttpResponse


def get_recommended_products(user, limit=4):
    top_selling_products = Product.objects.annotate(
        total_sales=Count('orderitem')
    ).order_by('-total_sales')[:limit]

    if user.is_authenticated:
        most_viewed_category = ProductViewLog.objects.filter(user=user)\
            .values('product__category')\
            .annotate(view_count=Count('product__category'))\
            .order_by('-view_count')\
            .first()

        if most_viewed_category:
            category_id = most_viewed_category['product__category']
            personalized_recommendations = Product.objects.filter(category_id=category_id)[:limit]
            if personalized_recommendations.exists():
                return personalized_recommendations
    return top_selling_products

def get_home(request):
    categories = Category.objects.all()
    
    ds_san_pham_hot = Product.objects.filter(is_hot=True)[:10] 
    laptop_hot = Product.objects.filter(category__name__icontains='Laptop')[:4]
    chuot_hot = Product.objects.filter(category__name__icontains='Chuột')[:4]
    banphim_hot = Product.objects.filter(category__name__icontains='Bàn phím')[:4]
    
    ds_goi_y = get_recommended_products(request.user, limit=4)
    
    context = {
        'categories': categories, 
        'ds_san_pham_hot': ds_san_pham_hot,
        'laptop_hot': laptop_hot,
        'chuot_hot': chuot_hot,
        'banphim_hot': banphim_hot,
        'ds_goi_y': ds_goi_y,
    }
    return render(request, 'home.html', context)

def product_page(request, category_id=None):
    products = Product.objects.all()
    current_category = None
    
    if category_id:
        current_category = get_object_or_404(Category, id=category_id)
        products = products.filter(category=current_category)
        
    query = request.GET.get('q')
    if query:
        query = query.strip() 
        products = products.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query)
        ).distinct() 

    sort_type = request.GET.get('sort', 'none')
    if sort_type == 'asc':
        products = products.order_by('price')
    elif sort_type == 'desc':
        products = products.order_by('-price')
    else:
        products = products.order_by('-id')

    categories = Category.objects.all()
    
    context = {
        'ds_tat_ca': products,
        'categories': categories,
        'current_category': current_category,
        'query': query,
        'sort_type': sort_type,
    }
    return render(request, 'products.html', context)

def product_detail(request, id):
    product = get_object_or_404(Product, id=id)
    
    if request.user.is_authenticated:
        ProductViewLog.objects.create(
            user=request.user,
            product=product
        )

    related_products = Product.objects.filter(category=product.category).exclude(id=id)[:4]
    reviews = product.reviews.all().order_by('-created_at')

    return render(request, 'detail.html', {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
    })

@login_required
def add_review(request, product_id):
    if request.method == "POST":
        product = get_object_or_404(Product, id=product_id)
        rating = request.POST.get('rating')
        comment = request.POST.get('comment', '').strip()
        
        if rating and comment:
            Review.objects.create(
                product=product,
                user=request.user,
                rating=int(rating),
                comment=comment
            )
            log_user_activity(request, "Đánh giá sản phẩm", f"Đánh giá {rating} sao cho sản phẩm '{product.name}'.")
            messages.success(request, "Cảm ơn bạn đã đánh giá sản phẩm!")
        else:
            messages.error(request, "Vui lòng nhập đầy đủ nội dung bình luận.")
            
    return redirect('product_detail', id=product_id)

def contact_page(request):
    if request.method == "POST":
        sender_name = request.POST.get('name')
        sender_email = request.POST.get('email')
        subject = request.POST.get('subject')
        message_content = request.POST.get('message')

        log_user_activity(
            request, 
            action="Gửi liên hệ", 
            description=f"Khách hàng '{sender_name}' ({sender_email}) gửi góp ý với tiêu đề: '{subject}'"
        )
        
        ContactMessage.objects.create(
            name=sender_name,
            email=sender_email,
            subject=subject,
            message=message_content
        )
        
        messages.success(request, "Cảm ơn bạn đã gửi liên hệ! Chúng tôi sẽ phản hồi sớm nhất.")
        return redirect('contact')

    return render(request, 'contact.html')

@login_required
def cart_detail(request):
    cart_items = Cart.objects.filter(user=request.user)
    total_price = sum(item.product.price * item.quantity for item in cart_items)
    
    context = {
        'cart_items': cart_items,
        'total_price': total_price,
    }
    return render(request, 'cart.html', context)

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart_item, created = Cart.objects.get_or_create(user=request.user, product=product)
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
        messages.success(request, f"Đã tăng số lượng {product.name} trong giỏ hàng.")
    else:
        messages.success(request, f"Đã thêm {product.name} vào giỏ hàng.")
        
    log_user_activity(request, "Thêm vào giỏ hàng", f"Thêm sản phẩm '{product.name}' vào giỏ hàng (Số lượng: 1).")
    return redirect('cart_detail')

@login_required
def update_cart_quantity(request, item_id, action):
    cart_item = get_object_or_404(Cart, id=item_id, user=request.user)
    product = cart_item.product
    
    if action == 'increment':
        if cart_item.quantity + 1 > product.stock:
            messages.error(request, f"Sản phẩm '{product.name}' hiện đã đến giới hạn tồn kho.")
        else:
            cart_item.quantity += 1
            cart_item.save()
            log_user_activity(request, "Cập nhật giỏ hàng", f"Tăng số lượng sản phẩm '{product.name}' lên thành {cart_item.quantity} cái.")
            
    elif action == 'decrement':
        if cart_item.quantity - 1 < 1:
            cart_item.quantity = 1
        else:
            cart_item.quantity -= 1
        cart_item.save()
        log_user_activity(request, "Cập nhật giỏ hàng", f"Giảm số lượng sản phẩm '{product.name}' xuống còn {cart_item.quantity} cái.")

    return redirect('cart_detail')

@login_required
def remove_from_cart(request, cart_item_id):
    item = get_object_or_404(Cart, id=cart_item_id, user=request.user)
    p_name = item.product.name
    item.delete()
    log_user_activity(request, "Xóa khỏi giỏ hàng", f"Loại bỏ hoàn toàn sản phẩm '{p_name}' ra khỏi giỏ hàng.")
    messages.success(request, "Đã loại bỏ sản phẩm khỏi giỏ hàng.")
    return redirect('cart_detail')

@login_required
def checkout(request):
    cart_items = Cart.objects.filter(user=request.user)

    if not cart_items.exists():
        messages.info(request, "Giỏ hàng của bạn đang trống.")
        return redirect('home')

    for item in cart_items:
        if item.quantity > item.product.stock:
            messages.error(
                request, 
                f"Sản phẩm '{item.product.name}' chỉ còn {item.product.stock} sản phẩm trong kho. "
                f"Vui lòng giảm số lượng mua (Hiện tại bạn đang muốn mua {item.quantity})."
            )
            return redirect('cart_detail')

    total_price = sum(item.product.price * item.quantity for item in cart_items)

    if request.method == 'POST':
        request.session['checkout_info'] = {
            'full_name': request.POST.get('full_name'),
            'phone': request.POST.get('phone'),
            'province': request.POST.get('province'),
            'district': request.POST.get('district'),
            'ward': request.POST.get('ward'),
            'address_detail': request.POST.get('address_detail')
        }
        return redirect('payment')

    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'total_price': total_price
    })

@login_required
def payment_view(request):
    checkout_info = request.session.get('checkout_info')
    if not checkout_info:
        messages.error(request, "Vui lòng nhập thông tin giao hàng trước.")
        return redirect('checkout')

    cart_items = Cart.objects.filter(user=request.user)
    if not cart_items.exists():
        return redirect('cart_detail')
        
    total_price = sum(item.product.price * item.quantity for item in cart_items)

    if request.method == "POST":
        payment_method = request.POST.get('payment_method')
        if not payment_method:
            messages.error(request, "Vui lòng chọn một phương thức thanh toán!")
            return render(request, 'payment.html', {'cart_items': cart_items, 'total_price': total_price})

        for item in cart_items:
            if item.quantity > item.product.stock:
                if 'checkout_info' in request.session:
                    del request.session['checkout_info']
                messages.error(
                    request, 
                    f"Đặt hàng thất bại! Sản phẩm '{item.product.name}' vừa bị hết hàng hoặc không đủ số lượng tồn kho."
                )
                return redirect('cart_detail')
        
        p_status = 'UNPAID' if payment_method == 'COD' else 'PENDING_CHECK'

        new_order = Order.objects.create(
            user=request.user,
            full_name=checkout_info.get('full_name'),
            phone=checkout_info.get('phone'),
            province=checkout_info.get('province'),
            district=checkout_info.get('district'),
            ward=checkout_info.get('ward'),
            address_detail=checkout_info.get('address_detail'),
            total_price=total_price,
            status='Pending',
            payment_status=p_status,
            payment_confirmed_at=None 
        )
        
        for item in cart_items:
            OrderItem.objects.create(
                order=new_order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price
            )
            item.product.stock -= item.quantity
            item.product.save()
            
        cart_items.delete()
        if 'checkout_info' in request.session:
            del request.session['checkout_info']
            
        method_text = "Thanh toán qua mã QR" if payment_method == 'QR' else "Thanh toán khi nhận hàng (COD)"
        log_user_activity(
            request, 
            "Đặt hàng", 
            f"Đặt hàng thành công đơn (#{new_order.id}). Hình thức: {method_text}. Tổng tiền: {total_price}đ."
        )
        
        return redirect('ordersuccess', order_id=new_order.id)

    return render(request, 'payment.html', {
        'cart_items': cart_items,
        'total_price': total_price,
    })

@login_required
def order_success_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'ordersuccess.html', {'order': order})

@login_required(login_url='login')
def my_orders_view(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    context = {
        'orders': orders
    }
    return render(request, 'my_orders.html', context)

def register_view(request):
    if request.method == "POST":
        u = request.POST.get('username')
        e = request.POST.get('email')
        p = request.POST.get('password')
        cp = request.POST.get('confirm_password')
        
        if p != cp:
            messages.error(request, "Mật khẩu không khớp!")
        elif User.objects.filter(username=u).exists():
            messages.error(request, "Tên tài khoản đã tồn tại!")
        else:
            User.objects.create_user(username=u, email=e, password=p)
            log_user_activity(request, "Đăng ký", f"Đăng ký tài khoản mới thành công với tên đăng nhập: {u}")
            messages.success(request, "Đăng ký thành công! Hãy đăng nhập.")
            return redirect('login')
    return render(request, 'register.html')

def login_view(request):
    if request.method == "POST":
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(username=u, password=p)
        
        if user is not None:
            login(request, user)
            log_user_activity(request, "Đăng nhập", "Đăng nhập vào hệ thống website.")
            return redirect('home')
        else:
            messages.error(request, "Tên đăng nhập hoặc mật khẩu không đúng!")
            
    return render(request, 'login.html')

def logout_view(request):
    if request.user.is_authenticated:
        log_user_activity(request, "Đăng xuất", f"Người dùng '{request.user.username}' đã đăng xuất khỏi hệ thống.")
    logout(request)
    return redirect('home')

@login_required
def profile_view(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        full_name = request.POST.get('full_name', '').strip()
        gender = request.POST.get('gender')
        birth_date_str = request.POST.get('birth_date')
        phone = request.POST.get('phone', '').strip()

        if full_name:
            request.user.first_name = full_name 
            request.user.save()

        profile.gender = gender
        profile.phone = phone
        
        if birth_date_str:
            try:
                profile.birth_date = birth_date_str
            except Exception:
                messages.error(request, "Định dạng ngày sinh không hợp lệ.")
                return redirect('profile')

        profile.save()
        log_user_activity(request, "Cập nhật hồ sơ", "Thay đổi thông tin cá nhân (Họ tên / Số điện thoại / Ngày sinh).")

        messages.success(request, "Cập nhật thông tin cá nhân thành công!")
        return redirect('profile')

    return render(request, 'profile.html', {'user': request.user})

@staff_member_required
def admin_dashboard(request):
    period = request.GET.get('period', '1m')
    now = timezone.now()
    
    if period == '6m':
        start_date = now - timedelta(days=180)
    elif period == '1y':
        start_date = now - timedelta(days=365)
    elif period == '3y':
        start_date = now - timedelta(days=1095)
    else:
        start_date = now - timedelta(days=30) 

    total_revenue_data = OrderItem.objects.filter(
        order__created_at__gte=start_date,
        order__payment_status='PAID'
    ).aggregate(
        total=Sum(ExpressionWrapper(F('quantity') * F('price'), output_field=DecimalField()))
    )
    total_revenue = total_revenue_data['total'] or 0

    total_orders = Order.objects.filter(created_at__gte=start_date).count()

    total_users = User.objects.filter(date_joined__gte=start_date, is_staff=False).count()

    total_items_sold_data = OrderItem.objects.filter(
        order__created_at__gte=start_date,
        order__payment_status='PAID'
    ).aggregate(total_qty=Sum('quantity'))
    total_items_sold = total_items_sold_data['total_qty'] or 0

    low_stock_products = Product.objects.filter(stock__lte=10).order_by('stock')[:5]

    top_revenue_queryset = OrderItem.objects.filter(
        order__created_at__gte=start_date,
        order__payment_status='PAID'
    ).values('product__name').annotate(
        total_revenue=Sum(ExpressionWrapper(F('quantity') * F('price'), output_field=DecimalField()))
    ).order_by('-total_revenue')[:5]

    top_viewed_queryset = ProductViewLog.objects.filter(
        timestamp__gte=start_date
    ).values('product__name').annotate(
        total_views=Count('id')
    ).order_by('-total_views')[:5]

    context = {
        'current_period': period,
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'total_users': total_users,
        'total_items_sold': total_items_sold,
        'low_stock_products': low_stock_products,
        'chart_labels': json.dumps([item['product__name'] for item in top_revenue_queryset]),
        'chart_data': json.dumps([int(item['total_revenue']) for item in top_revenue_queryset]),
        'view_labels': json.dumps([item['product__name'] for item in top_viewed_queryset]),
        'view_data': json.dumps([item['total_views'] for item in top_viewed_queryset]),
    }
    return render(request, 'dashboard.html', context)

@staff_member_required
def export_revenue_excel(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Bao Cao Doanh Thu"
    ws.views.sheetView[0].showGridLines = True 

    navy_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    white_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    center_align = Alignment(horizontal="center", vertical="center")

    headers = ["STT", "Tên Sản Phẩm", "Số Lượng Đã Bán", "Doanh Thu Thu Về (đ)"]
    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=text)
        cell.fill = navy_fill
        cell.font = white_font
        cell.alignment = center_align

    items = OrderItem.objects.filter(order__payment_status='PAID').values('product__name').annotate(
        total_qty=Sum('quantity'),
        total_revenue=Sum(ExpressionWrapper(F('quantity') * F('price'), output_field=DecimalField()))
    ).order_by('-total_revenue')

    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    for idx, item in enumerate(items, start=1):
        row_num = idx + 1
        ws.cell(row=row_num, column=1, value=idx).alignment = center_align
        ws.cell(row=row_num, column=2, value=item['product__name'])
        ws.cell(row=row_num, column=3, value=item['total_qty']).alignment = center_align
        
        rev_cell = ws.cell(row=row_num, column=4, value=int(item['total_revenue']))
        rev_cell.number_format = '#,##0' 
        
        for col_idx in range(1, 5):
            ws.cell(row=row_num, column=col_idx).border = thin_border

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f"attachment; filename=Bao_Cao_Doanh_Thu_{timezone.now().strftime('%Y%m%d')}.xlsx"
    wb.save(response)
    return response
