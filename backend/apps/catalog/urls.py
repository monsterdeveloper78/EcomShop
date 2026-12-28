from django.urls import path
from . import views

urlpatterns = [
    path("storefront/home/", views.storefront_home, name="storefront-home"),
    path("storefront/products/<str:slug>/", views.product_detail, name="product-detail"),
    path("admin/dashboard/", views.admin_dashboard, name="admin-dashboard"),
    path("admin/products/", views.admin_product_hub, name="admin-product-hub"),
    path(
        "admin/products/<int:product_id>/publish/",
        views.admin_product_publish,
        name="admin-product-publish",
    ),
]
