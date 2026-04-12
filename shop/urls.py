from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from . import views_admin

urlpatterns = [
    # Customer URLs
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('repair-request/', views.repair_request, name='repair_request'),
    path('repair-status/', views.repair_status, name='repair_status'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='shop/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    
    # Admin URLs (for shopkeeper)
    path('admin-panel/', views_admin.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/products/', views_admin.admin_products, name='admin_products'),
    path('admin-panel/products/add/', views_admin.admin_product_add, name='admin_product_add'),
    path('admin-panel/products/edit/<int:product_id>/', views_admin.admin_product_edit, name='admin_product_edit'),
    path('admin-panel/products/delete/<int:product_id>/', views_admin.admin_product_delete, name='admin_product_delete'),
    path('admin-panel/orders/', views_admin.admin_orders, name='admin_orders'),
    path('admin-panel/orders/<int:order_id>/', views_admin.admin_order_detail, name='admin_order_detail'),
    path('admin-panel/repairs/', views_admin.admin_repairs, name='admin_repairs'),
    path('admin-panel/repairs/<int:repair_id>/', views_admin.admin_repair_detail, name='admin_repair_detail'),
    path('admin-panel/categories/', views_admin.admin_categories, name='admin_categories'),
    path('admin-panel/categories/add/', views_admin.admin_category_add, name='admin_category_add'),
    path('admin-panel/categories/edit/<int:category_id>/', views_admin.admin_category_edit, name='admin_category_edit'),
    path('admin-panel/categories/delete/<int:category_id>/', views_admin.admin_category_delete, name='admin_category_delete'),
]