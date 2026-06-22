from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Q, Sum, Count, Avg
from django.shortcuts import get_object_or_404
from decimal import Decimal
from django.contrib.auth.models import User
from django.utils import timezone


from .models import (
    Category, Product, RepairRequest, Cart, CartItem,
    Order, OrderItem, ProductReview, Wishlist
)
from.serializers import (
    CategorySerializer, ProductListSerializer, ProductDetailSerializer,
    CartSerializer, CartItemSerializer, OrderListSerializer, OrderDetailSerializer,
    OrderCreateSerializer, ProductReviewSerializer, RepairRequestListSerializer,
    RepairRequestDetailSerializer, RepairRequestCreateSerializer,
    WishlistSerializer, UserSerializer, ClientDashboardSerializer
)

                  
                  
                  # publist api endpoints

@api_view(['GET'])
def api_home(request):
    return Response({
        'message': 'welcome to the shop api',
        'version': '1.0',
        'endpoints': {
            'products': '/api/products/',
            'categories': '/api/categories/',
            'product_detail': '/api/products/<slug>/',
            'register': '/api/register/',
            'login': '/api/login/',
        }
    })


@api_view(['GET'])
def api_categories(request):
#list all categories
    categories = Category.objects.all()
    serializer = CategorySerializer(categories, many=True)
    return Response(serializer.data)



@api_view(['GET'])
def api_products(request):
    #list all products with filter
    products = Product.objects.filter(is_available=True)

    #search filter
    search = request.GET.get('search')
    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(brand__icontains=search) |
            Q(description__icontains=search)
        )
    
    # category filter
    category = request.GET.get('category')
    if category:
        products = products.filter(category__slug=category)

    
    # brand filter
    brand = request.GET.get('brand')
    if brand:
        products = products.filter(brand=brand)

    #price range filter
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price_lte=max_price)
    

    # condition filter
    condition = request.GET.get('condition')
    if condition:
        products = products.filter(condition=condition)

    #sorting
    sort = request.GET.get('sort')
    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    else:
        products = products.order_by('-created_at')

    
    # pagination
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 12))
    start = (page - 1) * page_size
    end = start + page_size

    total = products.count()
    products_page = products[start:end]

    serializer = ProductListSerializer(products_page, many=True)

    return Response({
        'count': total,
        'page': page,
        'page_size': page_size,
        'total_pages': (total + page_size - 1) // page_size,
        'results': serializer.data
    })



@api_view(['GET'])
def api_product_detail(request, slug):
    #get single product
    product = get_object_or_404(Product, slug=slug, is_available=True)
    serializer = ProductDetailSerializer(product)
    return Response(serializer.data)



                    # cart api (authenticated)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_cart(request):
    #get user's cart
    cart, created = Cart.objects.get_or_create(user=request.user)
    serializer = CartSerializer(cart)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_add_to_cart(request):
    # add item to cart
    product_id = request.data.get('product_id')
    quantity = int(request.data.get('quantity', 1))

    product = get_object_or_404(Product, id=product_id)


    # check stock
    if product.stock < quantity:
        return Response({
            'error': f'Only {product.stock} items available in stock'}, status=status.HTTP_400_BAD_REQUEST)
    
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': quantity}
    )

    if not created:
        cart_item.quantity += quantity
        if cart_item.quantity > product.stock:
            return Response({
                'error': f'Cannot add {quantity} more. Only {product.stock - (cart_item.quantity - quantity)} available'}, status=status.HTTP_400_BAD_REQUEST)
        
        cart_item.save()
    
    return Response({
        'message': f'{product.name} added to cart',
        'cart': CartSerializer(cart).data
    })


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def api_update_cart_item(request, item_id):
    # update cart item quantity
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    quantity = int(request.data.get('quantity', 1))

    if quantity <= 0:
        cart_item.delete()
        message = 'Item removed from cart'
    else:
        #check stock 
        if quantity > cart_item.product.stock:
            return Response({
                'error': f'Only {cart_item.product.stock} items available'}, status=status.HTTP_400_BAD_REQUEST)
        
        cart_item.quantity = quantity
        cart_item.save()
        message = 'Cart updated'

    
    cart = Cart.objects.get(user=request.user)
    return Response({
        'message': message,
        'cart': CartSerializer(cart).data
    })



@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def api_remove_from_cart(request, item_id):
    # remove item from cart
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart_item.delete()

    cart = Cart.objects.get(user=request.user)
    return Response({
        'message': 'Item removed from cart',
        'cart': CartSerializer(cart).data
    })
        


                # order api (authenticated)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')


    #filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    serializer = OrderListSerializer(orders, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_order_detail(request, order_id):
    # get single order details
    order = get_object_or_404(Order, id=order_id, user=request.user)
    serializer = OrderDetailSerializer(order)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_create_order(request):
    #create a new order from cart
    cart = get_object_or_404(Cart, user=request.user)
    cart_items = CartItem.objects.filter(cart=cart)


    if not cart_items.exists():
        return Response({'error': 'Your cart is empty'}, status=status.HTTP_400_BAD_REQUEST)
    
    for item in cart_items:
        if item.quantity > item.product.stock:
            return Response({
                'error': f'{item.product.name} has only {item.product.stock} in stock'}, status=status.HTTP_400_BAD_REQUEST)
        
    

    # calculate totals
    from decimal import Decimal
    subtotal = cart.get_total_price()
    gst = subtotal * Decimal('0.18')
    shipping_charge = Decimal('0')
    total = subtotal + gst + shipping_charge


    # create order
    order_data = {
        'full_name': request.data.get('full_name', request.user.get_full_name()),
        'eamil': request.data.get('email', request.user.email),
        'phone': request.data.get('phone'),
        'address_line1': request.data.get('address_line1'),
        'address_line2': request.data.get('address_line2', ''),
        'city': request.data.get('city'),
        'state': request.data.get('state'),
        'pincode': request.data.get('pincode'),
        'payment_method': request.data.get('payment_method', 'cod'),
        'order_notes': request.data.get('order_notes', ''),
    }

    order = Order.objects.create(
        user=request.user,
        total_amount=total,
        status = 'pending',
        **order_data
    )


    # create order items
    for cart_item in cart_items:
        OrderItem.objects.create(
            order=order,
            product=cart_item.product,
            quantity=cart_item.quantity,
            price=cart_item.product.price
        )
        # reduct stock
        cart_item.product.stock -= cart_item.quantity
        cart_item.product.is_available = cart_item.product.stock > 0
        cart_item.product.save()

    
    # clear cart
    cart_items.delete()

    serializer = OrderDetailSerializer(order)
    return Response({
        'message': f'Order #{order.id} created successfully',
        'order': serializer.data
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_cancel_order(request, order_id):
    # cancle and order ( if in cancellable status)
    order = get_object_or_404(Order, id=order_id, user=request.user)

    if not order.can_cancel():
        return Response({
            'error': f'Order with status "{order.status}" cannot be cancelled'
        }, status = status.HTTP_400_BAD_REQUEST)
    

    order.status = 'cancelled'
    order.cancelled_at = timezone.now()
    order.save()

    # restore stock
    for item in order.items.all():
        item.product.stock += item.quantity
        item.product.is_available = True
        item.product.save()

    
    return Response({
        'message': f'Order #{order.order_number} cancelled successfully',
        'status': order.status
    })



                    #  repair api (authenticated)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_my_repairs(request):
    # get user's repair requests
    repairs = RepairRequest.objects.filter(user=request.user).order_by('-created_at')

    status_filter = request.GET.get('status')
    if status_filter:
        repairs = repairs.filter(status=status_filter)

    
    serializer = RepairRequestListSerializer(repairs, many=True)
    return Response(serializer.data)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_repair_detail(request, repair_id):
    #get single repair request details
    repair = get_object_or_404(RepairRequest, id=repair_id, user=request.user)
    serializer = RepairRequestDetailSerializer(repair)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_create_repair(request):
    # create new repair request
    serializer = RepairRequestCreateSerializer(data=request.data, context={'request': request})

    if serializer.is_valid():
        repair = serializer.save()
        return Response({
            'message': 'Repair request submitted successfully',
            'repair': RepairRequestDetailSerializer(repair).data
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


                    # wishlist api (authenticated)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_wishlist(request):
    #get user's wishlist
    wishlist_items = Wishlist.objects.filter(user=request.user)
    serializer = WishlistSerializer(wishlist_items, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_add_to_wishlist(request):
    #add product to wishlist
    product_id = request.data.get('product_id')
    product = get_object_or_404(Product, id=product_id)

    Wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )

    if created:
        return Response({
            'message': f'{product.name} added to wishlist'
        }, status=status.HTTP_201_CREATED)
    else:
        return Response({
            'message': f'{product.name} already in wishlist'
        }, status=status.HTTP_200_OK)
    
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def api_remove_from_wishlist(request, product_id):
    # remove product from wishlist
    product = get_object_or_404(Product, id=product_id)
    deleted, _ = Wishlist.objects.filter(
        user=request.user,
        product=product
    ).delete()

    if deleted:
        return Response({
            'message': f'{product.name} removed from wishlist'
        })
    else:
        return Response({
            'error': 'Product not in wishlist'
        }, status=status.HTTP_404_NOT_FOUND)
    

                    # review api

@api_view(['GET'])
def api_product_reviews(request, product_id):
    # get reviews for a product
    product = get_object_or_404(Product, id=product_id)
    reviews = product.reviews.filter(is_approved=True)
    serializer = ProductReviewSerializer(reviews, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_create_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    reviews = product.reviews.filter(is_approved=True)
    serializer = ProductReviewSerializer(reviews, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_create_review(request, product_id):
    # create a review for a product

    product = get_object_or_404(Product, id=product_id)

    # check if user has purchased this product
    has_purchased = Order.objects.filter(
        user = request.user,
        status='delivered',
        items__product=product
    ).exists()


    if not has_purchased:
        return Response({
            'error': 'You can only review product you have purchsed'
        }, status = status.HTTP_404_FORBIDDEDN)
    

    # check if already reviewed
    existing_review = ProductReview.objects.filter(
        product=product,
        user=request.user
    ).first()


    if existing_review:
        return Response({
            'error': 'You have already reviewed this product'
        }, status=status.HTTP_404_BAD_REQUEST)
    
    data = {
        'product': product.id,
        'rating': request.data.get('rating'),
        'comment': request.data.get('comment'),
        'reviewer_namem': request.user.username
    }

    serializer = ProductReviewSerializer(data=data, context={'request':request})
    if serializer.is_valid():
        review = serializer.save()
        return Response({
            'message': 'Review submitted successfully',
            'review': ProductReviewSerializer(review).data
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


                # authentication api

@api_view(['POST'])
@permission_classes([AllowAny])
def api_register(request):
    # user registration
    serializer = UserSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return Response({
            'message': 'User created successfully',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

                
                
                
                    #client/admin api
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_client_dashboard(request):
    # dashboard statistics for client/admin

    if not request.user.is_staff:
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    period = request.GET.get('period', 'today')
    today = timezone.now().date()

    if period == 'today':
        start_date = today
        end_date = today + timezone.timedelta(days=1)
    elif period == 'week':
        start_date = today - timezone.timedelta(days=today.weekday())
        end_date = today + timezone.timedelta(days=1)
    elif period == 'month':
        start_date = today.replace(day=1)
        end_date = today + timezone.timedelta(days=1)
    else:
        start_date = today - timezone.timedelta(days=30)
        end_date = today + timezone.timedelta(days=1)

    
    #orders
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    delivered_orders = Order.objects.filter(status='delivered')


    # revenue
    total_revenue = delivered_orders.aggregate(total=Sum('total_amount'))['total']  or 0

    period_orders = Order.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lt=end_date
    )
    period_revenue = period_orders.filter(status='delivered').aggregate(total=Sum('total_amount'))['total'] or 0


    # products
    total_products = Product.objects.count()
    low_stock = Product.objects.filter(stock__lt=10, stock__gt=0).count()
    out_of_stock = Product.objects.filter(stock=0).count()


    # repairs
    total_repairs = RepairRequest.objects.count()
    pending_repairs = RepairRequest.objects.filter(status='pending').count()
    completed_repairs = RepairRequest.objects.filter(status='in_progress').count()
    in_progress_repairs = RepairRequest.objects.filter(status='in_progress').count()


    # Reviews
    total_reviews = ProductReview.objects.filter(is_approve=True).count()
    avg_rating = ProductReview.objects.filter(is_approved=True).aggregate(avg=Avg('rating'))['avg'] or 0

    
    # recent items
    recent_orders = Order.objects.all().order_by('-created_at')[:10]
    recent_repairs = RepairRequest.objects.all().order_by('-created_at')[:10]

    data = {
        'total_orders': total_orders,
        'total_revenue': float(total_revenue),
        'pending_orders': pending_orders,
        'period_revenue': float(period_revenue),
        'period_orders_count': period_orders.count(),
        'total_products': total_products,
        'low_stock_products': low_stock,
        'out_of_stok_products': out_of_stock,
        'total_products': total_products,
        'low_stock_products': out_of_stock,
        'total_repairs': total_repairs,
        'pending_repairs': pending_repairs,
        'completed_repairs': completed_repairs,
        'in_progress_repairs': in_progress_repairs,
        'total_reviews': total_reviews,
        'average_rating': float(avg_rating),
        'recent_orders': OrderListSerializer(recent_orders, many=True).data,
        'recent_repairs': RepairRequestListSerializer(recent_repairs, many=True).data,
    }

    return Response(data)