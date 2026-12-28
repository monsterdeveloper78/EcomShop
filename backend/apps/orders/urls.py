from django.urls import path
from . import views

urlpatterns = [
    path("cart/", views.cart_detail, name="cart-detail"),
    path("cart/items/", views.cart_add_item, name="cart-add-item"),
    path("cart/items/<int:item_id>/", views.cart_remove_item, name="cart-remove-item"),
    path("checkout/", views.checkout_view, name="checkout"),
    path("checkout/quote/", views.checkout_quote_view, name="checkout-quote"),
    path("orders/", views.my_orders_view, name="my-orders"),
]
