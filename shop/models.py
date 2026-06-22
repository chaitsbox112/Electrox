from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from decimal import Decimal
from django.utils import timezone

# Product Category Model
class Category(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)  # Removed null=True, blank=True
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']


# Product Model
class Product(models.Model):
    CONDITION_CHOICES = [
        ('new', 'New'),
        ('refurbished', 'Refurbished'),
        ('used', 'Used'),
    ]
    
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    brand = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='new')
    model_number = models.CharField(max_length=100, blank=True, null=True)
    warranty_months = models.IntegerField(default=0)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        # Auto-set availability based on stock
        self.is_available = self.stock > 0
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('product_detail', args=[self.slug])
    
    def get_highlights_list(self):
        """Return highlights as a list from localStorage or database"""
        # This will be handled by frontend JavaScript
        return []
    
    class Meta:
        ordering = ['-created_at']


# Cart Model
class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Cart of {self.user.username}"
    
    def get_total_price(self):
        from decimal import Decimal
        total = Decimal('0')
        for item in self.items.all():
            total += item.get_total_price()
        return total
    
    def get_total_items(self):
        total = 0
        for item in self.items.all():
            total += item.quantity
        return total
    
    def clear_cart(self):
        self.items.all().delete()
    
    class Meta:
        db_table = 'shop_cart'


# Cart Item Model
class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    
    def __str__(self):
        return f"{self.quantity} x {self.product.name}"
    
    def get_total_price(self):
        from decimal import Decimal
        return self.product.price * Decimal(str(self.quantity))
    
    class Meta:
        db_table = 'shop_cart_item'


# Order Model (Complete with all payment methods)
class Order(models.Model):
    # Order Status Choices
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('confirmed', 'Confirmed'),
        ('shipped', 'Shipped'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    
    # Payment Method Choices
    PAYMENT_METHOD_CHOICES = [
        ('cod', 'Cash on Delivery'),
        ('card', 'Credit/Debit Card'),
        ('upi', 'UPI (Google Pay, PhonePe, etc.)'),
        ('netbanking', 'Net Banking'),
        ('wallet', 'Wallet'),
    ]
    
    # Payment Status Choices
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    # Basic Information
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    order_number = models.CharField(max_length=20, unique=True, blank=True)
    
    # Customer Details
    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    landmark = models.CharField(max_length=255, blank=True, null=True)
    
    # Order Details
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shipping_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Payment Details
    payment_method = models.CharField(max_length=50, choices=PAYMENT_METHOD_CHOICES, default='cod')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    payment_id = models.CharField(max_length=200, blank=True, null=True)
    payment_response = models.TextField(blank=True, null=True)
    
    # UPI Specific Fields
    upi_id = models.CharField(max_length=100, blank=True, null=True)
    upi_transaction_id = models.CharField(max_length=100, blank=True, null=True)
    
    # Card Specific Fields (masked)
    card_last_four = models.CharField(max_length=4, blank=True, null=True)
    card_type = models.CharField(max_length=20, blank=True, null=True)
    
    # Net Banking Specific
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    
    # Order Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Additional Info
    order_notes = models.TextField(blank=True, null=True)
    delivery_instructions = models.TextField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    delivered_at = models.DateTimeField(blank=True, null=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return f"Order #{self.order_number or self.id} - {self.full_name}"
    
    def save(self, *args, **kwargs):
        # Generate unique order number if not exists
        if not self.order_number:
            import random
            import string
            date_str = timezone.now().strftime('%Y%m%d')
            random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            self.order_number = f"ORD-{date_str}-{random_str}"
        super().save(*args, **kwargs)
    
    def get_full_address(self):
        address = self.address_line1
        if self.address_line2:
            address += f", {self.address_line2}"
        address += f", {self.city}, {self.state} - {self.pincode}"
        if self.landmark:
            address += f" (Near: {self.landmark})"
        return address
    
    def get_status_badge_color(self):
        status_colors = {
            'pending': 'warning',
            'processing': 'info',
            'confirmed': 'primary',
            'shipped': 'primary',
            'out_for_delivery': 'info',
            'delivered': 'success',
            'cancelled': 'danger',
            'refunded': 'secondary',
        }
        return status_colors.get(self.status, 'secondary')
    
    def get_payment_method_display_name(self):
        payment_names = {
            'cod': 'Cash on Delivery',
            'card': 'Credit/Debit Card',
            'upi': 'UPI Payment',
            'netbanking': 'Net Banking',
            'wallet': 'Digital Wallet',
        }
        return payment_names.get(self.payment_method, self.payment_method)
    
    def can_cancel(self):
        return self.status in ['pending', 'processing', 'confirmed']
    
    def can_return(self):
        return self.status == 'delivered' and self.delivered_at
        
    class Meta:
        ordering = ['-created_at']


# Order Item Model
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"{self.quantity} x {self.product.name} (Order #{self.order.order_number})"
    
    def get_total_price(self):
        from decimal import Decimal
        return self.price * Decimal(str(self.quantity))
    
    class Meta:
        ordering = ['id']


# Product Review Model
class ProductReview(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews', null=True, blank=True)
    reviewer_name = models.CharField(max_length=100)
    rating = models.IntegerField()
    comment = models.TextField()
    reply = models.TextField(blank=True, null=True)
    reply_date = models.DateTimeField(blank=True, null=True)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Review for {self.product.name} - {self.rating} stars"
    
    class Meta:
        ordering = ['-created_at']


# Repair Request Model
# Repair Request Model
class RepairRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('diagnosed', 'Diagnosed'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='repair_requests')
    full_name = models.CharField(max_length=200, default='')
    product_name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100)
    model_number = models.CharField(max_length=100, blank=True, null=True)
    product_type = models.CharField(max_length=50, blank=True, null=True)
    issue_description = models.TextField()
    image = models.ImageField(upload_to='repairs_request/images/', blank=True, null=True)
    video = models.FileField(upload_to='repairs_request/videos/', blank=True, null=True, help_text='Upload a video (mp4, MOV, AVI - max 50MB)')
    preferred_date = models.DateField(default=timezone.now)
    preferred_time = models.CharField(max_length=50, default='10:00 AM')
    address = models.TextField(null=True, blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    pickup_required = models.BooleanField(default=False)  # ← ADD THIS LINE
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    expected_completion_date = models.DateField(blank=True, null=True)
    technician_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Repair Request #{self.id} - {self.product_name}"
    
    def get_status_badge_color(self):
        status_colors = {
            'pending': 'warning',
            'diagnosed': 'info',
            'in_progress': 'primary',
            'completed': 'success',
            'cancelled': 'danger',
        }
        return status_colors.get(self.status, 'secondary')
    

    def is_image(self):
        if self.image:
            return True
        return False
    
    def is_video(self):
        if self.video:
            return True
        return False
    
    
    class Meta:
        ordering = ['-created_at']

# Wishlist Model
class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-added_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.product.name}"