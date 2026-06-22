from django.contrib import admin
from .models import Category, Product, RepairRequest, Order, OrderItem, Cart, CartItem, ProductReview, Wishlist
from django.utils.html import format_html


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['image_preview', 'name', 'slug', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'updated_at']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 8px;" />', obj.image.url)
        return format_html('<span style="color: gray;">No Image</span>')
    image_preview.short_description = 'Image'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['image_preview', 'name', 'brand', 'price', 'stock', 'condition', 'is_available']
    list_filter = ['category', 'condition', 'is_available', 'brand']
    search_fields = ['name', 'brand', 'model_number']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['price', 'stock', 'is_available']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 8px;" />', obj.image.url)
        return format_html('<span style="color: gray;">No Image</span>')
    image_preview.short_description = 'Image'

    fieldsets = (
        ('Basic Information', {
            'fields': ('category', 'name', 'slug', 'brand', 'description')
        }),
        ('Pricing & Stock', {
            'fields': ('price', 'stock', 'condition', 'is_available')
        }),
        ('Product Image', {
            'fields': ('image',),
            'classes': ('wide',),
            'description': 'Upload product image (Recommended size: 500x500 px)'
        }),
        ('Additional Details', {
            'fields': ('model_number', 'warranty_months'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields['is_available'].initial = True
        return form


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user', 'full_name', 'total_amount', 'status', 'created_at', 'payment_method', 'payment_status', 'phone']
    list_filter = ['status', 'created_at', 'payment_method', 'payment_status']
    search_fields = ['user__username', 'full_name', 'email', 'order_number', 'phone']
    readonly_fields = ['order_number', 'created_at', 'updated_at']
    list_editable = ['status', 'payment_status']


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'product_image', 'product', 'quantity', 'price', 'get_total_price']
    list_filter = ['order__status']
    search_fields = ['product__name', 'order__order_number']
    readonly_fields = ['price']

    def product_image(self, obj):
        if obj.product and obj.product.image:  
            return format_html('<img src="{}" style="width: 40px; height: 40px; object-fit: cover; border-radius: 6px;" />', obj.product.image.url)
        return format_html('<span style="color: gray;">No Image</span>')
    product_image.short_description = 'Image'

    def get_total_price(self, obj):
        return f"₹{obj.get_total_price()}"
    get_total_price.short_description = 'Total Price'


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'get_item_count', 'get_total_price', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']

    def get_item_count(self, obj):
        return obj.items.count()
    get_item_count.short_description = 'Items Count'

    def get_total_price(self, obj):
        return f"₹{obj.get_total_price()}"
    get_total_price.short_description = 'Total Price'


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'cart', 'product_image', 'product', 'quantity', 'get_total_price']
    list_filter = ['cart__user']
    search_fields = ['product__name', 'cart__user__username']
    
    def product_image(self, obj):
        if obj.product and obj.product.image:
            return format_html('<img src="{}" style="width: 40px; height: 40px; object-fit: cover; border-radius: 6px;" />', obj.product.image.url)
        return format_html('<span style="color: gray;">No Image</span>')
    product_image.short_description = 'Image'
    
    def get_total_price(self, obj):
        return f"₹{obj.get_total_price()}"
    get_total_price.short_description = 'Total Price'


@admin.register(RepairRequest)
class RepairRequestAdmin(admin.ModelAdmin):
    list_display = ['id', 'full_name', 'product_name', 'brand', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['full_name', 'product_name', 'brand', 'model_number', 'email', 'phone']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['id', 'product_image', 'product', 'reviewer_name', 'rating', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved', 'created_at']
    search_fields = ['product__name', 'reviewer_name', 'comment']
    list_editable = ['is_approved']
    readonly_fields = ['created_at', 'updated_at']
    
    def product_image(self, obj):
        if obj.product and obj.product.image:
            return format_html('<img src="{}" style="width: 40px; height: 40px; object-fit: cover; border-radius: 6px;" />', obj.product.image.url)
        return format_html('<span style="color: gray;">No Image</span>')
    product_image.short_description = 'Image'


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'product_image', 'product', 'added_at']
    list_filter = ['added_at']
    search_fields = ['user__username', 'product__name']
    readonly_fields = ['added_at']
    
    def product_image(self, obj):
        if obj.product and obj.product.image:
            return format_html('<img src="{}" style="width: 40px; height: 40px; object-fit: cover; border-radius: 6px;" />', obj.product.image.url)
        return format_html('<span style="color: gray;">No Image</span>')
    product_image.short_description = 'Image'


# Custom admin site header
admin.site.site_header = "ElectroShop Admin Panel"
admin.site.site_title = "ElectroShop Admin"
admin.site.index_title = "Welcome to ElectroShop Admin Panel"

# NO duplicate registrations needed below because @admin.register() already registers them