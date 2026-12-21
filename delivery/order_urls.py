from django.urls import path

from . import orders

urlpatterns = [
    path("cart/", orders.view_cart, name="view_cart"),
    path("cart/status/", orders.cart_status, name="cart_status"),
    path("add-to-cart/<int:item_id>/", orders.add_to_cart, name="add_to_cart"),
    path(
        "remove-from-cart/<int:item_id>/",
        orders.remove_from_cart,
        name="remove_from_cart",
    ),
    path(
        "update-quantity/<int:item_id>/<str:action>/",
        orders.update_quantity,
        name="update_quantity",
    ),
    path("checkout/", orders.checkout, name="checkout"),
    path("payment-success/", orders.payment_success, name="payment_success"),
    path("orders/", orders.history, name="orders"),
]
