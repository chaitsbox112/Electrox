from rest_framework import serializers
from django.contrib.auth.models import User
from decimal import Decimal
from .models import Product, Order, RepairRequest, Category, Cart, CartItem, OrderItem, ProductReview, RepairRequest, Wishlist

# category serializer
class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'image', 'product_count', 'created_at']
        read_only_fields = ['slug', 'created_at']

    def get_product_count(self, obj):
        return obj.products.filter(is_available=True).count()



# product serializer 
# used for listing products
class ProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_slug = serializers.CharField(source='category.slug', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'brand', 'price', 'stock',
            'image', 'condition', 'is_available', 'category_name',
            'category_slug', 'created_at'
        ]


class ProductDetailSerializer(serializers.ModelSerializer):
     # for single product view (full details)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_slug = serializers.CharField(source='category.slug', read_only=True)
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'category', 'category_name', 'category_slug', 'name', 'slug',
            'brand', 'description', 'price', 'stock', 'image', 'condition',
            'model_number', 'warranty_months', 'is_availabe', 'average_rating',
            'review_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['slug', 'created_at', 'updated_at']


    def get_average_rating(self, obj):
        reviews = obj.reviews.filter(is_approved = True)
        if reviews.exists():
            return round(reviews.aggeragate(models.Avg('rating'))['rating__avg'], 1)

        return 0

    def get_review_count(self, obj):
        return obj.reviews.filter(is_approved=True).count()



# cartitem serializers
class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    product_image = serializers.ImageField(source='product.image', read_only=True)
    total_price = serializers.SerializerMethodField()


    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_name', 'product_price', 'product_iamge', 'quantity', 'total_price']


    def get_total_price(self, obj):
        return obj.get_total_price()



class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()
    user_email = serializers.EmailField(source='user.email', read_only=True)

    
    class Meta:
        model = Cart
        fields = ['id', 'user', 'user_email', 'items', 'total_price', 'total_items', 'created_at']
        read_only_fields = ['user', 'created_at']


    def get_total_price(self, obj):
        return obj.get_total_price()

    
    def get_total_items(self, obj):
        return obj.get_total_items()



# order serializers
class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_image = serializers.ImageField(source='product.image', read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'product_image', 'quantity', 'price', 'total_price']
    
    
    def get_total_price(self, obj):
        return obj.get_total_price()



class OrderListSerializer(serializers.ModelSerializer):
    # used for order listing
    total_items = serializers.SerializerMethodField()
    status_badge_color = serializers.CharField(read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display_name', read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'full_name', 'total_amount', 'status',
            'payment_method', 'payment_method_display', 'payment_status',
            'total_items', 'status_badge_color', 'created_at'
        ]
    
    def get_total_items(self, obj):
        return obj.items.count()




class OrderDetailSerializer(serializers.ModelSerializer):
    # used for single order view (full details)
    items = OrderItemSerializer(many=True, read_only=True)
    status_badge_color = serializers.CharField(read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display_name', read_only=True)
    full_address = serializers.CharField(source='get_full_address', read_only=True)


    class Meta:
        model = Order
        fields = '__all__' # all fields for full details
        read_only_fields = ['order_number', 'created_at', 'updated_at']



class OrderCreateSerializer(serializers.ModelSerializer):
    # used when creating a new order
    items_data = serializers.ListField(
        child = serializers.DictField(),
        write_only = True,
        required = False,
        help_text = 'List of {product_id: xxx, quantity: xxx}'
    )
    
    class Meta:
        model = Order
        fields = [
            'full_name', 'email', 'phone', 'address_line1', 'address_line2',
            'city', 'state', 'pincode', 'landmark', 'payment_method',
            'payment_id', 'upitransaction_id', 'order_notes', 'delivery_instructions',
            'items_data'
        ]

        def create(self, validated_data):
            items_data = validated_data.pop('items_data', [])
            request = self.context.get('request')

            #create order
            order = Order.objects.create(user=request.user, **validated_data)

            # create order items from cart or provided data
            if items_data:
                for item in items_data:
                    product = Product.objects.get(id=item['product_id'])
                    OrderItem.objects.create(
                        order = order,
                        product = product,
                        quantity = item['quantity'],
                        price = product.price
                    )
            else:
                cart = Cart.objects.get(user=request.user)
                for cart_item in cart.items.all():
                    OrderItem.objects.create(
                        order = order,
                        product = cart_item.product,
                        quantity = cart_item.quantity,
                        price = cart_item.product.price
                    )
                # clear cart after order
                cart.clear_cart()

            return order


# product review serializer
class ProductReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    formatted_date = serializers.DateTimeField(source='created_at', format="%b %d %Y", read_only=True)

    class Meta:
        model = ProductReview
        fields = [
            'id', 'product', 'user', 'user_name', 'reviewer_name',
            'rating', 'comment', 'reply', 'reply_date', 'is_approved',
            'formatted_date', 'created_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']

    
    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['user'] = request.user
            validated_data['reviewer_name'] = request.user.username
        return super().create(validated_data)

# repair request serializer
class RepairRequestListSerializer(serializers.ModelSerializer):
    # used for listing repair request
    status_badge_color = serializers.CharField(source = 'get_status_badge_color', read_only=True)
    user_name = serializers.CharField(source = 'user.username', read_only =True)

    class Meta:
        model = RepairRequest
        fields = [
            'id', 'user', 'user_name', 'product_name', 'brand', 'status',
            'status_badge_color', 'estimated cost', 'created_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']


class RepairRequestDetailSerializer(serializers.ModelSerializer):
    # used for single repair requst view
    status_badge_color = serializers.CharField(source='get_status_badge_color', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = RepairRequest
        fields = '__all__'
        read_only_fields = ['user', 'created_at', 'updated_at']


class RepairRequestCreateSerializer(serializers.ModelSerializer):
    # used when creating a new repair request
    class Meta:
        model = RepairRequest
        fields = [
            'full_name', 'product_name', 'brand', 'model_number', 'issue_description',
            'preferred_date', 'preferred_time', 'address', 'phone', 'email'

        ]
    
    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['user'] = request.user
        return super().create(validated_data)


# wishlist serializer
class WishlistSerializer(serializers.ModelSerializer):
    product_details = ProductListSerializer(source='product', read_only=True)
    added_date = serializers.DateTimeField(source='added_at', format="%b %d, %Y", read_only=True)

    class Meta:
        model = Wishlist
        fields = ['id', 'product', 'product_details', 'added_date', 'added_at']
        read_only_fields = ['usre', 'added_at']



# client statistics serializer (for dashboard)
class ClientDashboardSerializer(serializers.Serializer):
    total_orders = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    pending_orders = serializers.IntegerField()
    cancelled_orders = serializers.IntegerField()

    total_products = serializers.IntegerField()
    low_stock_products = serializers.IntegerField()
    out_of_stock_products = serializers.IntegerField()

    total_repairs = serializers.IntegerField()
    pending_repairs = serializers.IntegerField()
    completed_repairs = serializers.IntegerField()
    in_progress_repairs = serializers.IntegerField()


    total_reviews = serializers.IntegerField()
    average_rating = serializers.FloatField()

    recent_orders = OrderListSerializer(many=True)
    recent_repairs = RepairRequestListSerializer(many=True)



# user serializer (for registration/profile)

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'password', 'date_joined']
        read_only_fields = ['date_joined']

    
    def create(self, validated_date):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name = validated_data.get('fist_name', ''),
            last_name = validated_data.get('last_name', '')
        )

        # create a cart for the new user
        Cart.objects.create(user=user)
        return user