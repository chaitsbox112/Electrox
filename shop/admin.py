from django.contrib import admin
from .models import Category, Product, RepairRequest, Order, OrderItem, Cart, CartItem

class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'brand', 'price', 'stock', 'condition', 'is_available']
    list_filter = ['category', 'condition', 'is_available', 'brand']
    search_fields = ['name', 'brand', 'model_number']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['price', 'stock', 'is_available']

class RepairRequestAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'product_type', 'brand', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'product_type', 'brand']

class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'full_name', 'total_amount', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'full_name', 'email']

admin.site.register(Category)
admin.site.register(Product, ProductAdmin)
admin.site.register(RepairRequest, RepairRequestAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(OrderItem)
admin.site.register(Cart)
admin.site.register(CartItem)