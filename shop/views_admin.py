from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Avg
from datetime import datetime, timedelta
from django.contrib.auth.models import User
from .models import Product, Category, RepairRequest, Order, OrderItem
from .forms import ProductForm, CategoryForm

@staff_member_required
def admin_dashboard(request):
    # Get current date and date ranges
    today = timezone.now().date()
    start_of_week = today - timedelta(days=today.weekday())
    start_of_month = today.replace(day=1)
    last_30_days = today - timedelta(days=30)
    
    # Get filter from request (default: today)
    period = request.GET.get('period', 'today')
    
    if period == 'today':
        start_date = today
        end_date = today + timedelta(days=1)
    elif period == 'week':
        start_date = start_of_week
        end_date = today + timedelta(days=1)
    elif period == 'month':
        start_date = start_of_month
        end_date = today + timedelta(days=1)
    elif period == 'year':
        start_date = today.replace(month=1, day=1)
        end_date = today + timedelta(days=1)
    else:
        start_date = last_30_days
        end_date = today + timedelta(days=1)
    
    # Basic Statistics
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    total_repairs = RepairRequest.objects.count()
    pending_repairs = RepairRequest.objects.filter(status='pending').count()
    total_products = Product.objects.count()
    low_stock = Product.objects.filter(stock__lt=10).count()
    total_customers = User.objects.filter(is_staff=False).count()
    
    # Revenue Calculations
    delivered_orders = Order.objects.filter(status='delivered')
    total_revenue = 0
    for order in delivered_orders:
        total_revenue += order.total_amount
    
    # Revenue for selected period
    period_orders = Order.objects.filter(
        status='delivered',
        created_at__date__gte=start_date,
        created_at__date__lt=end_date
    )
    period_revenue = 0
    for order in period_orders:
        period_revenue += order.total_amount
    period_orders_count = period_orders.count()
    
    # Previous period revenue (for growth calculation)
    period_days = (end_date - start_date).days
    prev_start_date = start_date - timedelta(days=period_days)
    prev_end_date = start_date
    prev_period_orders = Order.objects.filter(
        status='delivered',
        created_at__date__gte=prev_start_date,
        created_at__date__lt=prev_end_date
    )
    prev_period_revenue = 0
    for order in prev_period_orders:
        prev_period_revenue += order.total_amount
    
    # Revenue growth percentage
    if prev_period_revenue > 0:
        revenue_growth = ((period_revenue - prev_period_revenue) / prev_period_revenue) * 100
    else:
        revenue_growth = 100 if period_revenue > 0 else 0
    
    # Recent items
    recent_orders = Order.objects.all().order_by('-created_at')[:10]
    recent_repairs = RepairRequest.objects.all().order_by('-created_at')[:10]
    low_stock_products = Product.objects.filter(stock__lt=10)[:10]
    
    # Daily Sales for Chart (Last 7 days)
    daily_sales = []
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        daily_total = 0
        orders_on_date = Order.objects.filter(
            status='delivered',
            created_at__date=date
        )
        for order in orders_on_date:
            daily_total += order.total_amount
        
        orders_count = Order.objects.filter(created_at__date=date).count()
        
        daily_sales.append({
            'date': date.strftime('%a, %d %b'),
            'sales': float(daily_total),
            'orders': orders_count
        })
    
    # Top Selling Products
    top_products = []
    product_sales = {}
    
    order_items = OrderItem.objects.filter(order__status='delivered').select_related('product')
    for item in order_items:
        product_name = item.product.name
        if product_name not in product_sales:
            product_sales[product_name] = {
                'product__name': item.product.name,
                'product__brand': item.product.brand,
                'total_quantity': 0,
                'total_revenue': 0
            }
        product_sales[product_name]['total_quantity'] += item.quantity
        product_sales[product_name]['total_revenue'] += item.price * item.quantity
    
    top_products = sorted(product_sales.values(), key=lambda x: x['total_quantity'], reverse=True)[:10]
    
    # Category Performance
    category_performance = []
    for category in Category.objects.all():
        total_sold = 0
        total_revenue_cat = 0
        
        category_products = Product.objects.filter(category=category)
        for product in category_products:
            order_items_cat = OrderItem.objects.filter(
                product=product,
                order__status='delivered'
            )
            for item in order_items_cat:
                total_sold += item.quantity
                total_revenue_cat += item.price * item.quantity
        
        if total_sold > 0:
            category_performance.append({
                'name': category.name,
                'total_sold': total_sold,
                'revenue': float(total_revenue_cat)
            })
    
    category_performance = sorted(category_performance, key=lambda x: x['revenue'], reverse=True)[:5]
    
    # Order Status Distribution
    order_status_counts = {
        'pending': Order.objects.filter(status='pending').count(),
        'processing': Order.objects.filter(status='processing').count(),
        'shipped': Order.objects.filter(status='shipped').count(),
        'delivered': Order.objects.filter(status='delivered').count(),
        'cancelled': Order.objects.filter(status='cancelled').count(),
    }
    
    # Repair Status Distribution
    repair_status_counts = {
        'pending': RepairRequest.objects.filter(status='pending').count(),
        'diagnosed': RepairRequest.objects.filter(status='diagnosed').count(),
        'in_progress': RepairRequest.objects.filter(status='in_progress').count(),
        'completed': RepairRequest.objects.filter(status='completed').count(),
        'cancelled': RepairRequest.objects.filter(status='cancelled').count(),
    }
    
    # Monthly Revenue (Last 6 months)
    monthly_revenue = []
    for i in range(5, -1, -1):
        month_date = today.replace(day=1) - timedelta(days=30*i)
        month_start = month_date.replace(day=1)
        
        if month_date.month == 12:
            month_end = month_date.replace(year=month_date.year+1, month=1, day=1)
        else:
            month_end = month_date.replace(month=month_date.month+1, day=1)
        
        month_revenue = 0
        month_orders = Order.objects.filter(
            status='delivered',
            created_at__date__gte=month_start,
            created_at__date__lt=month_end
        )
        for order in month_orders:
            month_revenue += order.total_amount
        
        monthly_revenue.append({
            'month': month_date.strftime('%b %Y'),
            'revenue': float(month_revenue)
        })
    
    # Average Order Value
    total_amount_sum = 0
    order_count = 0
    for order in delivered_orders:
        total_amount_sum += order.total_amount
        order_count += 1
    
    avg_order_value = total_amount_sum / order_count if order_count > 0 else 0
    
    # Most Active Customers
    customer_data = {}
    for order in delivered_orders:
        username = order.user.username
        email = order.user.email
        if username not in customer_data:
            customer_data[username] = {
                'user__username': username,
                'user__email': email,
                'total_orders': 0,
                'total_spent': 0
            }
        customer_data[username]['total_orders'] += 1
        customer_data[username]['total_spent'] += order.total_amount
    
    top_customers = sorted(customer_data.values(), key=lambda x: x['total_spent'], reverse=True)[:5]
    
    # Repair Completion Rate
    completed_repairs = RepairRequest.objects.filter(status='completed').count()
    repair_completion_rate = (completed_repairs / total_repairs * 100) if total_repairs > 0 else 0
    
    # Average Repair Time
    completed_with_dates = RepairRequest.objects.filter(status='completed')
    avg_repair_days = 0
    if completed_with_dates.exists():
        total_days = 0
        for repair in completed_with_dates:
            if repair.updated_at:
                days_taken = (repair.updated_at.date() - repair.created_at.date()).days
                total_days += days_taken
        avg_repair_days = total_days / completed_with_dates.count()
    
    context = {
        # Basic Stats
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'total_repairs': total_repairs,
        'pending_repairs': pending_repairs,
        'total_products': total_products,
        'low_stock': low_stock,
        'total_customers': total_customers,
        'total_revenue': total_revenue,
        
        # Period Stats
        'period_revenue': period_revenue,
        'period_orders_count': period_orders_count,
        'revenue_growth': revenue_growth,
        'selected_period': period,
        
        # Recent Items
        'recent_orders': recent_orders,
        'recent_repairs': recent_repairs,
        'low_stock_products': low_stock_products,
        
        # Analytics Data
        'daily_sales': daily_sales,
        'top_products': top_products,
        'category_performance': category_performance,
        'order_status_counts': order_status_counts,
        'repair_status_counts': repair_status_counts,
        'monthly_revenue': monthly_revenue,
        'avg_order_value': avg_order_value,
        'top_customers': top_customers,
        'repair_completion_rate': repair_completion_rate,
        'avg_repair_days': avg_repair_days,
        
        'now': timezone.now(),
    }
    return render(request, 'shop/admin/dashboard.html', context)

@staff_member_required
def admin_products(request):
    products = Product.objects.all().order_by('-created_at')
    return render(request, 'shop/admin/products.html', {'products': products})

@staff_member_required
def admin_product_add(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product added successfully!')
            return redirect('admin_products')
    else:
        form = ProductForm()
    
    categories = Category.objects.all()
    return render(request, 'shop/admin/product_form.html', {
        'form': form,
        'categories': categories,
        'title': 'Add Product',
        'product': None
    })

@staff_member_required
def admin_product_edit(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('admin_products')
    else:
        form = ProductForm(instance=product)
    
    categories = Category.objects.all()
    return render(request, 'shop/admin/product_form.html', {
        'form': form,
        'categories': categories,
        'title': 'Edit Product',
        'product': product
    })

@staff_member_required
def admin_product_delete(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted successfully!')
        return redirect('admin_products')
    return render(request, 'shop/admin/confirm_delete.html', {'item': product, 'type': 'product'})

@staff_member_required
def admin_orders(request):
    orders = Order.objects.all().order_by('-created_at')
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(request, 'shop/admin/orders.html', {'orders': orders})

@staff_member_required
def admin_order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        status = request.POST.get('status')
        order.status = status
        order.save()
        messages.success(request, f'Order #{order.id} status updated to {order.get_status_display()}')
        return redirect('admin_order_detail', order_id=order.id)
    return render(request, 'shop/admin/order_detail.html', {'order': order})

@staff_member_required
def admin_repairs(request):
    repairs = RepairRequest.objects.all().order_by('-created_at')
    status_filter = request.GET.get('status')
    if status_filter:
        repairs = repairs.filter(status=status_filter)
    return render(request, 'shop/admin/repairs.html', {'repairs': repairs})

@staff_member_required
def admin_repair_detail(request, repair_id):
    repair = get_object_or_404(RepairRequest, id=repair_id)
    if request.method == 'POST':
        repair.status = request.POST.get('status')
        estimated_cost = request.POST.get('estimated_cost')
        if estimated_cost:
            repair.estimated_cost = estimated_cost
        expected_date = request.POST.get('expected_completion_date')
        if expected_date:
            repair.expected_completion_date = expected_date
        repair.technician_notes = request.POST.get('technician_notes')
        repair.save()
        messages.success(request, f'Repair #{repair.id} updated successfully!')
        return redirect('admin_repair_detail', repair_id=repair.id)
    return render(request, 'shop/admin/repair_detail.html', {'repair': repair})

@staff_member_required
def admin_categories(request):
    categories = Category.objects.all()
    return render(request, 'shop/admin/categories.html', {'categories': categories})

@staff_member_required
def admin_category_add(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added successfully!')
            return redirect('admin_categories')
    else:
        form = CategoryForm()
    return render(request, 'shop/admin/category_form.html', {'form': form, 'title': 'Add Category', 'category': None})

@staff_member_required
def admin_category_edit(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully!')
            return redirect('admin_categories')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'shop/admin/category_form.html', {'form': form, 'title': 'Edit Category', 'category': category})

@staff_member_required
def admin_category_delete(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted successfully!')
        return redirect('admin_categories')
    return render(request, 'shop/admin/confirm_delete.html', {'item': category, 'type': 'category'})