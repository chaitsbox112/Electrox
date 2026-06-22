from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
from django.http import JsonResponse
from .models import Category, Product, RepairRequest, Cart, CartItem, Order, OrderItem, ProductReview
from .forms import ProductForm, CategoryForm
from django.utils.text import slugify
import json


# ==================== PUBLIC VIEWS ====================

def home(request):
    featured_products = Product.objects.filter(is_available=True)[:8]
    categories = Category.objects.all()
    return render(request, 'shop/home.html', {
        'featured_products': featured_products,
        'categories': categories,
    })

def product_list(request):
    products = Product.objects.filter(is_available=True)
    categories = Category.objects.all()
    
    unique_brands = Product.objects.filter(is_available=True).values_list('brand', flat=True).distinct()

    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(brand__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Category filter
    category_slug = request.GET.get('category')
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    
    # Price filter
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    
    # Brand filter
    brand = request.GET.get('brand')
    if brand:
        products = products.filter(brand=brand)
    
    # Condition filter
    condition = request.GET.get('condition')
    if condition:
        products = products.filter(condition=condition)
    
    # Sort
    sort_by = request.GET.get('sort')
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    else:
        products = products.order_by('-created_at')
    
    # Pagination
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    return render(request, 'shop/product_list.html', {
        'products': products,
        'categories': categories,
        'unique_brands': unique_brands,
    })

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_available=True)
    related_products = Product.objects.filter(
        category=product.category, 
        is_available=True
    ).exclude(id=product.id)[:4]
    return render(request, 'shop/product_detail.html', {
        'product': product,
        'related_products': related_products,
    })

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
        messages.success(request, f'Updated {product.name} quantity in cart!')
    else:
        messages.success(request, f'{product.name} added to cart!')
    
    return redirect('cart_detail')

@login_required
def cart_detail(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    return render(request, 'shop/cart.html', {'cart': cart})

@login_required
def update_cart_item(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity > 0 and quantity <= cart_item.product.stock:
            cart_item.quantity = quantity
            cart_item.save()
            messages.success(request, 'Cart updated!')
        else:
            messages.error(request, 'Invalid quantity!')
    
    return redirect('cart_detail')

@login_required
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    product_name = cart_item.product.name
    cart_item.delete()
    messages.success(request, f'{product_name} removed from cart!')
    return redirect('cart_detail')

@login_required
def get_items(request):
    get_total_items = 0
    cart_items = get_object_or_404(CartItem)
    for items in cart_items:
        get_total_items+=1
    return get_total_items

@login_required
def checkout(request):
    # Get user's cart
    try:
        cart = Cart.objects.get(user=request.user)
    except Cart.DoesNotExist:
        messages.warning(request, 'Your cart is empty!')
        return redirect('cart_detail')
    
    cart_items = CartItem.objects.filter(cart=cart).select_related('product')
    
    # Check if cart is empty
    if not cart_items.exists():
        messages.warning(request, 'Your cart is empty!')
        return redirect('cart_detail')
    
    # Calculate totals - FIXED: Convert to Decimal properly
    from decimal import Decimal
    
    subtotal = cart.get_total_price()
    gst = subtotal * Decimal('0.18')  # Use Decimal instead of float
    gst = round(gst, 2)  # Round to 2 decimal places
    shipping_charge = Decimal('0')  # Free shipping as Decimal
    total = subtotal + gst + shipping_charge
    
    if request.method == 'POST':
        # Get form data
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address_line1 = request.POST.get('address_line1', '').strip()
        address_line2 = request.POST.get('address_line2', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()
        payment_method = request.POST.get('payment_method', 'cod')
        order_notes = request.POST.get('order_notes', '').strip()
        
        # Validation
        errors = []
        if not full_name:
            errors.append('Please enter your full name')
        if not email:
            errors.append('Please enter your email address')
        if not phone:
            errors.append('Please enter your phone number')
        elif not phone.isdigit() or len(phone) != 10:
            errors.append('Please enter a valid 10-digit phone number')
        if not address_line1:
            errors.append('Please enter your address')
        if not city:
            errors.append('Please enter your city')
        if not state:
            errors.append('Please enter your state')
        if not pincode:
            errors.append('Please enter your PIN code')
        elif not pincode.isdigit() or len(pincode) != 6:
            errors.append('Please enter a valid 6-digit PIN code')
        
        if errors:
            for error in errors:
                messages.error(request, error)
            # Return to checkout page with errors
            context = {
                'cart': cart,
                'cart_items': cart_items,
                'subtotal': subtotal,
                'gst': gst,
                'shipping_charge': shipping_charge,
                'total': total,
                'form_data': request.POST,
            }
            return render(request, 'shop/checkout.html', context)
        
        # Create full address
        full_address = f"{address_line1}"
        if address_line2:
            full_address += f", {address_line2}"
        full_address += f", {city}, {state} - {pincode}"
        
        # Create order

        order = Order.objects.create(
            user=request.user,
            full_name=full_name,
            email=email,
            phone=phone,
            address_line1 = address_line1,
            address_line2 = address_line2,
            payment_method=payment_method,
            order_notes=order_notes,
            total_amount=total,
            status='pending'
        )
        
        # Create order items
        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.price
            )
        
        # Clear the cart
        cart_items.delete()
        
        # Update cart total
        cart.total_price = Decimal('0')
        cart.save()
        
        # Success message
        messages.success(request, f'Order #{order.id} placed successfully!')
        
        # Redirect based on payment method
        if payment_method == 'cod':
            return redirect('order_confirmation', order_id=order.id)
        else:
            return redirect('order_confirmation', order_id=order.id)
    
    # GET request - show checkout form
    context = {
        'cart': cart,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'gst': gst,
        'shipping_charge': shipping_charge,
        'total': total,
        'form_data': {},
    }
    return render(request, 'shop/checkout.html', context)

@login_required
def order_confirmation(request, order_id):
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        order_items = OrderItem.objects.filter(order=order).select_related('product')
    except Order.DoesNotExist:
        messages.error(request, 'Order not found!')
        return redirect('home')
    
    context = {
        'order': order,
        'order_items': order_items,
    }
    return render(request, 'shop/order_confirmation.html', context)

@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/my_orders.html', {'orders': orders})

@login_required
def repair_request(request):
    if request.method == 'POST':
        pickup_required = request.POST.get('pickup_required') == 'on'
        
        # Only get address if pickup is required
        address = request.POST.get('address') if pickup_required else None
        
        # Validate: if pickup is required, address must be provided
        if pickup_required and not address:
            messages.error(request, 'Please provide your pickup address when requesting doorstep pickup.')
            return render(request, 'shop/repair_request.html')
        
        # Create the repair request with correct field names
        repair = RepairRequest.objects.create(
            user=request.user,
            full_name=request.POST.get('full_name', request.user.get_full_name()),
            product_name=request.POST.get('product_type'),  # Your form uses 'product_type'
            brand=request.POST.get('brand'),
            model_number=request.POST.get('model'),  # Your form uses 'model'
            issue_description=request.POST.get('issue_description'),
            preferred_date=request.POST.get('purchase_date') or timezone.now().date(),  # Your form uses 'purchase_date'
            preferred_time='10:00 AM',  # Default value since not in form
            address=address,  # Will be None if pickup not required
            phone=request.POST.get('phone', ''),  # Add phone field to your template
            email=request.POST.get('email', request.user.email),  # Add email field to your template
            pickup_required=pickup_required,  # Now this field exists
        )

        if request.FILES.get('image'):
            image_file = request.FILES['image']
            # validate image size(max 10mb)
            if image_file.size > 10 * 1024: # 10 mb
                messages.error(request, 'Image file is too large. Maximum size is 10rs.')
                repair.delete() # cleanup
                return render(request, 'shop/repair_request.html')
            repair.image = image_file

        # handle video upload
        if request.FILES.get('video'):
            video_file = request.FILES['video']
            # video size (max 50mb)
            if video_file.size > 50 * 1024 * 1024:
                messages.error(request, 'Video file is too large. Maximum isze is 50MB')
                repair.delete()
                return render(request, 'shop/repair_request.html')
            
            # validate video extension
            video_extension = ['.mp4', '.nov', '.avi','.webm', '.mkv', '3gp']

            import os
            ext = os.path.splitext(video_file.name)[1].lower()
            if ext not in video_extension:
                messages.error(request, f'Unsupported video format. Supported formats: {", ".join(video_extension)}')
                repair.delte()
                return render(request, 'shop/repair_request.html')
            
            repair.video = video_file
        
        repair.save()
        messages.success(request, 'Repair request submitted successfully! We will contact you soon.')
        return redirect('repair_status')
    
    return render(request, 'shop/repair_request.html')


@login_required
def repair_status(request):
    repairs = RepairRequest.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/repair_status.html', {'repairs': repairs})

def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password == confirm_password:
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists!')
            elif User.objects.filter(email=email).exists():
                messages.error(request, 'Email already registered!')
            else:
                user = User.objects.create_user(username=username, email=email, password=password)
                login(request, user)
                messages.success(request, 'Registration successful! Welcome to ElectroShop!')
                return redirect('home')
        else:
            messages.error(request, 'Passwords do not match!')
    
    return render(request, 'shop/register.html')

def about(request):
    return render(request, 'shop/about.html')

def contact(request):
    return render(request, 'shop/contact.html')

# google maps 
def contact_page(request):
    context = {
        'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY,
    }
    return render(request, 'contact.html', context)