from django.urls import path, include
from django.contrib.auth import views as auth_views
from . import views
from . import views_admin
from . import api_views

urlpatterns = [

    # api urls
    path('api/', api_views.api_home, name='api_home'),

    # product api
    path('api/categories/', api_views.api_categories, name='api_categories'),
    path('api/products/', api_views.api_products, name='api_products'),
    path('api/products/<slug:slug>/', api_views.api_product_detail, name='api_product_detail'),

    # cart api
    path('api/cart/', api_views.api_cart, name='api_cart'),
    path('api/cart/add/', api_views.api_add_to_cart, name='api_add_to_cart'),
    path('api/cart/update/<int:item_id>/', api_views.api_remove_from_cart, name='api_remove_from_cart'),

    #orders api
    path('api/orders/', api_views.api_my_orders, name='api_my_order'),
    path('api/orders/<int:order_id>/', api_views.api_order_detail, name='api_my_orders'),
    path('api/order/create/', api_views.api_create_order, name='api_create_order'),
    path('api/orders/<int:order_id>/', api_views.api_order_detail, name='api_order_detail'),
    path('api/orders/create/', api_views.api_create_order, name='api_create_order'),
    path('api/orders/<int:order_id>/cancel/', api_views.api_cancel_order, name='api_cancel)order'),


    # Repairs api
    path('api/repairs/create/', api_views.api_my_repairs, name='api_my_repair'),
    path('api/repairs/<int:repair_id>/', api_views.api_repair_detail, name='api_repair_detail'),
    path('api/repairs/create/', api_views.api_create_repair, name='api_create_repair'),

    # wishlist api
    path('api/wishlist/', api_views.api_wishlist, name='api_wishlist'),
    path('api/wishlist/add/', api_views.api_add_to_wishlist, name='api_add_to_wishlist'),
    path('api/wishlist/remove/<int:product_id>/', api_views.api_remove_from_wishlist, name='api_remove_from_wishlist'),


    # reviews api
    path('api/products/<int:product_id>/reviews/', api_views.api_product_reviews, name='api_product_reviews'),
    path('api/products/<int:product_id>/reviews/create/', api_views.api_create_review, name='api_create_review'),

    # auth api
    path('api/register/', api_views.api_register, name='api_register'),

    # admin.client api
    path('api/client/dashboard/', api_views.api_client_dashboard, name='api_client_dashboard'),




    # Customer URLs
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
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

    # Admin review management
    path('admin-panel/reviews/', views_admin.admin_reviews, name="admin_reviews"),
    path('admin-panel/reviews/reply/<int:review_id>/', views_admin.admin_review_reply, name='admin_review_reply'),
    path('admin-panel/reviews/delete/<int:review_id>/', views_admin.admin_review_delete, name='admin_review_delete'),
    path('admin-panel/reviews/toggle/<int:review_id>/', views_admin.admin_review_toggle_approve, name='admin_review_toggle'),
    path('admin-panel/reviews/delete/<int:review_id>/', views_admin.admin_review_delete, name='admin_review_delete')
]