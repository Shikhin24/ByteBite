"""Guest and customer carts, demo checkout, and confirmed test payments."""

import json
from decimal import Decimal

import razorpay
from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from requests.exceptions import RequestException

from .accounts import current_customer
from .models import Cart, CartItem, Item, Order, OrderLine

ZERO = Decimal("0.00")
GATEWAY_ERRORS = (
    razorpay.errors.BadRequestError,
    razorpay.errors.GatewayError,
    razorpay.errors.ServerError,
    RequestException,
    ValueError,
)


def _error(message, status=400):
    return JsonResponse({"error": message, "status": "failed"}, status=status)


def _payload(request):
    if request.content_type != "application/json":
        return request.POST
    try:
        data = json.loads(request.body)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _guest(request):
    return {int(k): v for k, v in request.session.get("guest_cart", {}).items()}


def _rows(request):
    customer_id = request.session.get("customer_id")
    if customer_id:
        return list(
            CartItem.objects.filter(cart__customer_id=customer_id)
            .select_related("item__restaurant")
            .order_by("pk")
        )
    quantities = _guest(request)
    dishes = Item.objects.select_related("restaurant").in_bulk(quantities)
    return [
        CartItem(item=dishes[k], quantity=q)
        for k, q in quantities.items()
        if k in dishes
    ]


def cart_quantities(request):
    customer_id = request.session.get("customer_id")
    if customer_id:
        return dict(
            CartItem.objects.filter(cart__customer_id=customer_id).values_list(
                "item_id", "quantity"
            )
        )
    return _guest(request)


def _summary(rows):
    for row in rows:
        row.subtotal = row.quantity * row.item.price
    return {
        "total_quantity": sum(row.quantity for row in rows),
        "total_price": sum((row.subtotal for row in rows), ZERO),
    }


def _locked_cart(user_id):
    # All writers acquire the same cart row before reading its contents.
    cart, _ = Cart.objects.select_for_update().get_or_create(customer_id=user_id)
    return cart


@transaction.atomic
def merge_guest(request, user):
    guest = _guest(request)
    if not guest:
        return True
    dishes = Item.objects.in_bulk(guest)
    cart = _locked_cart(user.pk)
    current = {row.item_id: row for row in cart.cart_items.select_related("item")}
    places = {item.restaurant_id for item in dishes.values()}
    places.update(row.item.restaurant_id for row in current.values())
    if len(places) > 1:
        return False
    added, updated = [], []
    for key, item in dishes.items():
        row = current.get(key) or CartItem(cart=cart, item=item, quantity=0)
        row.quantity += guest[key]
        (updated if row.pk else added).append(row)
    CartItem.objects.bulk_create(added)
    CartItem.objects.bulk_update(updated, ["quantity"])
    if dishes:
        cart.restaurant_id = places.pop()
        cart.save(update_fields=["restaurant"])
    request.session.pop("guest_cart", None)
    return True


@never_cache
@require_GET
def cart_status(request):
    quantities = cart_quantities(request)
    return JsonResponse(
        {
            "items": list(quantities),
            "quantities": quantities,
            "total_qty": sum(quantities.values()),
        }
    )


def _test_key():
    key = settings.RAZORPAY_KEY_ID or ""
    return key if key.startswith("rzp_test_") and settings.RAZORPAY_KEY_SECRET else ""


@never_cache
@require_GET
def view_cart(request):
    customer = current_customer(request)
    rows = _rows(request)
    totals = _summary(rows)
    return render(
        request,
        "cart.html",
        {
            "rows": rows,
            **totals,
            "cart_count": totals["total_quantity"],
            "customer": customer,
            "razorpay_key": _test_key(),
            "restaurant": rows[0].item.restaurant if rows else None,
        },
    )


def _change(request, item_id, action):
    try:
        units = int(request.POST.get("units", "1"))
    except ValueError:
        units = 0
    if not 1 <= units <= 99:
        return _error("Choose between 1 and 99 portions.")
    customer = current_customer(request)
    if customer:
        with transaction.atomic():
            cart = _locked_cart(customer.pk)
            rows = {r.item_id: r for r in cart.cart_items.select_related("item")}
            return _edit_rows(request, rows, item_id, action, units, cart=cart)

    # Guest carts need no database lock. Read the menu choice and cart in one trip.
    quantities = _guest(request)
    items = Item.objects.only("price", "restaurant_id").in_bulk({*quantities, item_id})
    rows = {
        k: CartItem(item=items[k], quantity=q)
        for k, q in quantities.items()
        if k in items
    }
    return _edit_rows(request, rows, item_id, action, units, item=items.get(item_id))


def _edit_rows(request, rows, item_id, action, units, *, cart=None, item=None):
    row = rows.get(item_id)
    if not row:
        if action != "add":
            return _error("Your cart changed. Refresh to see the latest items.", 409)
        if cart:
            item = (
                Item.objects.only("price", "restaurant_id").filter(pk=item_id).first()
            )
        if not item or item.price <= 0:
            return _error("This dish is no longer available.", 404)
        if any(r.item.restaurant_id != item.restaurant_id for r in rows.values()):
            return _error(
                "Finish or clear your current cart before switching restaurants.", 409
            )
        row = rows[item_id] = CartItem(item=item, quantity=0)
    row.quantity = (
        0
        if action == "remove"
        else row.quantity + (-units if action == "dec" else units)
    )
    if row.quantity < 0:
        return _error("Your cart changed. Refresh to see the latest items.", 409)
    if row.quantity > 99 and action in ("inc", "add"):
        return _error("Choose up to 99 portions of each dish.")
    if not row.quantity:
        rows.pop(item_id)

    if cart:
        if row.quantity:
            row.cart = cart
            row.save()
        else:
            row.delete()
        place = row.item.restaurant_id if rows else None
        if cart.restaurant_id != place:
            cart.restaurant_id = place
            cart.save(update_fields=["restaurant"])
    else:
        request.session["guest_cart"] = {str(k): r.quantity for k, r in rows.items()}

    totals = _summary(rows.values())
    return JsonResponse(
        {
            "status": "added" if action == "add" else "updated",
            "quantity": row.quantity,
            "line_total": row.quantity * row.item.price,
            "total_price": totals["total_price"],
            "cart_count": totals["total_quantity"],
            "total_qty": totals["total_quantity"],
        }
    )


@require_POST
def add_to_cart(request, item_id):
    return _change(request, item_id, "add")


@require_POST
def remove_from_cart(request, item_id):
    return _change(request, item_id, "remove")


@require_POST
def update_quantity(request, item_id, action):
    if action not in ("inc", "dec"):
        return _error("Choose increase or decrease.")
    return _change(request, item_id, action)


def _clear_if_unchanged(cart, lines):
    # A test gateway callback may arrive after the user changed their cart.
    current = set(cart.cart_items.values_list("item_id", "quantity", "item__price"))
    if current == {(line.item_id, line.quantity, line.price) for line in lines}:
        cart.cart_items.all().delete()
        cart.restaurant = None
        cart.save(update_fields=["restaurant"])


@require_POST
def checkout(request):
    customer = current_customer(request)
    if not customer:
        return _error("Sign in to place your order.", 401)
    data = _payload(request)
    address, mode = data.get("address"), data.get("mode")
    if not isinstance(address, str) or not 1 <= len(address.strip()) <= 500:
        return _error("Enter a delivery address of up to 500 characters.")
    if mode not in ("demo", "razorpay"):
        return _error("Choose a checkout method.")
    if mode == "razorpay" and not _test_key():
        return _error("Test payments are unavailable. Choose demo checkout.", 503)

    with transaction.atomic():
        cart = _locked_cart(customer.pk)
        rows = _rows(request)
        if not rows:
            return _error("Your cart is empty.", 409)
        if len({r.item.restaurant_id for r in rows}) != 1 or any(
            r.item.price <= 0 or r.quantity <= 0 for r in rows
        ):
            return _error("Please update your cart before ordering.", 409)
        total = _summary(rows)["total_price"]
        if total >= Decimal("1000000000000"):
            return _error("This order is too large. Please reduce the quantity.")
        if str(data.get("total")) != str(total):
            return _error("Your total changed. Refresh to review your cart.", 409)
        order = Order.objects.create(
            customer=customer,
            restaurant_name=rows[0].item.restaurant.name,
            address=address.strip(),
            total=total,
            status=Order.Status.DEMO if mode == "demo" else Order.Status.PENDING,
        )
        lines = OrderLine.objects.bulk_create(
            [
                OrderLine(
                    order=order,
                    item=r.item,
                    name=r.item.name,
                    price=r.item.price,
                    quantity=r.quantity,
                )
                for r in rows
            ]
        )
        if mode == "demo":
            _clear_if_unchanged(cart, lines)
            return JsonResponse({"status": "success", "order_id": order.pk})

    amount = int(total * 100)
    client = razorpay.Client(auth=(_test_key(), settings.RAZORPAY_KEY_SECRET))
    try:
        result = client.order.create(
            data={
                "amount": amount,
                "currency": "INR",
                "receipt": f"bytebite-{order.pk}",
            },
            timeout=10,
        )
    except GATEWAY_ERRORS:
        return _error("Test checkout could not start. Your cart is saved.", 502)
    if not isinstance(result, dict) or not result.get("id"):
        return _error(
            "Test checkout did not return an order ID. Your cart is saved.", 502
        )
    order.gateway_order = result["id"]
    order.save(update_fields=["gateway_order"])
    return JsonResponse(
        {"status": "pending", "order_id": order.gateway_order, "amount": amount}
    )


@require_POST
def payment_success(request):
    customer_id = request.session.get("customer_id")
    if not customer_id or not _test_key():
        return _error("Test checkout is unavailable.", 403)
    data = _payload(request)
    fields = ("razorpay_order_id", "razorpay_payment_id", "razorpay_signature")
    if not all(
        isinstance(data.get(k), str) and data[k].isascii() and 0 < len(data[k]) <= 100
        for k in fields
    ):
        return _error("Payment confirmation incomplete.")
    order = Order.objects.filter(
        customer_id=customer_id, gateway_order=data["razorpay_order_id"]
    ).first()
    if not order:
        return _error("Unknown order.", 404)
    payment_id = data["razorpay_payment_id"]
    client = razorpay.Client(auth=(_test_key(), settings.RAZORPAY_KEY_SECRET))
    try:
        verified = client.utility.verify_payment_signature(
            {
                "razorpay_order_id": order.gateway_order,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": data["razorpay_signature"],
            }
        )
        if not verified:
            return _error("Could not verify the test payment.")
        if order.status == Order.Status.PAID and order.gateway_payment == payment_id:
            return JsonResponse({"status": "success", "order_id": order.pk})
        payment = client.payment.fetch(payment_id, timeout=10)
    except razorpay.errors.SignatureVerificationError:
        return _error("Could not verify the test payment.", 400)
    except GATEWAY_ERRORS:
        return _error("Unable to confirm payment. Your cart is saved.", 502)
    if (
        not isinstance(payment, dict)
        or payment.get("status") != "captured"
        or payment.get("order_id") != order.gateway_order
        or payment.get("id") != payment_id
        or payment.get("currency") != "INR"
        or payment.get("amount") != int(order.total * 100)
    ):
        return _error("Payment is not confirmed for this order.", 409)
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status == Order.Status.PAID and order.gateway_payment != payment_id:
            return _error("A payment has already been confirmed for this order.", 409)
        if order.status == Order.Status.PENDING:
            order.gateway_payment = payment_id
            order.status = Order.Status.PAID
            order.save(update_fields=["status", "gateway_payment"])
            _clear_if_unchanged(_locked_cart(customer_id), order.lines.all())
    return JsonResponse({"status": "success", "order_id": order.pk})


@never_cache
@require_GET
def history(request):
    customer = current_customer(request)
    if not customer:
        return redirect("index")
    orders = customer.orders.exclude(status=Order.Status.PENDING).prefetch_related(
        "lines"
    )
    return render(
        request,
        "orders.html",
        {
            "customer": customer,
            "orders": orders,
        },
    )
