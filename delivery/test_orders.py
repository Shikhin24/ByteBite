from decimal import Decimal
from unittest.mock import patch

import razorpay
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import CartItem, Item, Order, Restaurant, User


@override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="")
class BasketTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create(username="Dara", email="dara@example.org")
        self.place = Restaurant.objects.create(name="Corner", area="West", rating=4)
        self.dish = Item.objects.create(
            restaurant=self.place, name="Tea", price=Decimal("24.90")
        )
        self.add = reverse("add_to_cart", args=[self.dish.pk])
        self.body = {"mode": "demo", "address": "2 West", "total": "24.90"}

    def login(self):
        session = self.client.session
        session["customer_id"] = self.customer.pk
        session.save()

    def test_cart_advertises_only_configured_test_checkout(self):
        for key, secret, enabled in (
            ("rzp_test_placeholder", "placeholder", True),
            ("rzp_live_placeholder", "placeholder", False),
            ("rzp_test_placeholder", "", False),
        ):
            with self.settings(RAZORPAY_KEY_ID=key, RAZORPAY_KEY_SECRET=secret):
                page = self.client.get("/cart/")
                self.assertEqual(b"Razorpay test checkout" in page.content, enabled)
                self.assertNotContains(page, "placeholder")

    def test_guest_merges_on_registration(self):
        self.assertEqual(self.client.post(self.add).json()["quantity"], 1)
        self.assertEqual(self.client.post("/checkout/", self.body).status_code, 401)
        response = self.client.post(
            reverse("signup"),
            {
                "username": "Sam",
                "email": "sam@example.org",
                "password": "testOnly2026",
                "next": "/cart/",
            },
        )
        self.assertRedirects(response, "/cart/", fetch_redirect_response=False)
        self.assertEqual(CartItem.objects.get().cart.customer.email, "sam@example.org")
        self.assertNotIn("guest_cart", self.client.session)

    def test_cart_validation(self):
        self.assertEqual(
            Client(enforce_csrf_checks=True).post(self.add).status_code, 403
        )
        self.assertEqual(self.client.get(self.add).status_code, 405)
        self.client.post(self.add)
        second = Restaurant.objects.create(name="Tea time", rating=4)
        other = Item.objects.create(restaurant=second, name="Coffee", price=15)
        self.assertEqual(
            self.client.post(reverse("add_to_cart", args=[other.pk])).status_code, 409
        )
        inc = reverse("update_quantity", args=[self.dish.pk, "inc"])
        self.assertEqual(self.client.post(inc).json()["total_price"], "49.80")
        remove = reverse("remove_from_cart", args=[self.dish.pk])
        self.assertEqual(self.client.post(remove).json()["cart_count"], 0)
        self.assertEqual(self.client.post(inc).status_code, 409)

    def test_demo_receipt_survives_catalog_changes(self):
        self.login()
        self.client.post(self.add)
        self.assertEqual(
            self.client.post("/checkout/", dict(self.body, total="1.00")).status_code,
            409,
        )
        self.assertEqual(
            self.client.post(
                "/checkout/", self.body, content_type="application/json"
            ).json()["status"],
            "success",
        )
        self.assertEqual(self.client.post("/checkout/", self.body).status_code, 409)
        self.assertFalse(CartItem.objects.exists())
        self.place.delete()
        order = Order.objects.get()
        self.assertEqual(order.status, Order.Status.DEMO)
        self.assertEqual(order.lines.get().subtotal, Decimal("24.90"))
        self.assertContains(self.client.get("/orders/"), "Tea")
        self.assertEqual(Client().get("/orders/").status_code, 302)

    def test_cart_query_bound(self):
        self.login()
        self.client.post(self.add)
        for n in range(19):
            item = Item.objects.create(restaurant=self.place, name=f"Dish {n}", price=1)
            CartItem.objects.create(cart=self.customer.cart, item=item)
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get("/cart/")
        self.assertContains(response, "Dish 18")
        self.assertEqual(response.context["total_quantity"], 20)
        self.assertLessEqual(len(queries), 5)

    def test_combined_taps_for_guests_and_customers(self):
        for signed_in in (False, True):
            if signed_in:
                self.login()
            result = self.client.post(self.add, {"units": "4"}).json()
            self.assertEqual(result["quantity"], 4)
            self.assertEqual(result["total_price"], "99.60")
            dec = reverse("update_quantity", args=[self.dish.pk, "dec"])
            self.assertEqual(self.client.post(dec, {"units": 5}).status_code, 409)
            for value in ("", "two", -1, 0, 96, 100):
                self.assertEqual(
                    self.client.post(self.add, {"units": value}).status_code, 400
                )
            self.assertEqual(self.client.post(dec, {"units": 3}).json()["total_qty"], 1)
            self.assertEqual(self.client.post(dec).json()["cart_count"], 0)

    def test_guest_add_reads_dishes_once_without_cart_transaction(self):
        self.client.post(self.add)
        other = Item.objects.create(restaurant=self.place, name="Coffee", price=35)
        with CaptureQueriesContext(connection) as queries:
            result = self.client.post(reverse("add_to_cart", args=[other.pk]))
        self.assertEqual(result.json()["total_qty"], 2)
        self.assertEqual(sum("delivery_item" in q["sql"] for q in queries), 1)
        self.assertFalse(any("delivery_cart" in q["sql"] for q in queries))

    def test_navigation_counts_units_across_sign_in(self):
        self.client.post(self.add)
        self.client.post(self.add)
        self.assertEqual(self.client.get("/").context["cart_count"], 2)
        self.client.post(
            "/signup",
            {"username": "Lee", "email": "lee@example.org", "password": "cart-test-93"},
        )
        self.assertEqual(self.client.get("/customer/").context["cart_count"], 2)
        self.client.post("/logout/")
        self.assertEqual(self.client.get("/").context["cart_count"], 0)

    @override_settings(
        RAZORPAY_KEY_ID="rzp_live_disabled", RAZORPAY_KEY_SECRET="placeholder"
    )
    def test_live_mode_rejected(self):
        self.login()
        self.client.post(self.add)
        self.assertEqual(
            self.client.post(
                "/checkout/", dict(self.body, mode="razorpay")
            ).status_code,
            503,
        )
        self.assertFalse(Order.objects.exists())

    @override_settings(
        RAZORPAY_KEY_ID="rzp_test_placeholder", RAZORPAY_KEY_SECRET="placeholder"
    )
    @patch("delivery.orders.razorpay.Client")
    def test_test_gateway_confirmation(self, gateway):
        self.login()
        self.client.post(self.add)
        client = gateway.return_value
        client.order.create.return_value = {"id": "order_1"}
        response = self.client.post("/checkout/", dict(self.body, mode="razorpay"))
        self.assertEqual(response.json()["amount"], 2490)
        payment = {
            "razorpay_order_id": "order_1",
            "razorpay_payment_id": "pay_1",
            "razorpay_signature": "test",
        }
        verify = client.utility.verify_payment_signature
        verify.side_effect = razorpay.errors.SignatureVerificationError("rejected")
        self.assertEqual(
            self.client.post("/payment-success/", payment).status_code, 400
        )
        verify.side_effect = None
        client.payment.fetch.return_value = {
            "order_id": "order_1",
            "id": "pay_1",
            "status": "captured",
            "amount": 100,
            "currency": "INR",
        }
        self.assertEqual(
            self.client.post("/payment-success/", payment).status_code, 409
        )
        self.assertTrue(CartItem.objects.exists())
        client.payment.fetch.return_value["amount"] = 2490
        self.assertEqual(
            self.client.post("/payment-success/", payment).json()["status"], "success"
        )
        self.assertEqual(Order.objects.get().status, Order.Status.PAID)
        self.assertFalse(CartItem.objects.exists())
        self.client.post(self.add)
        self.client.post("/payment-success/", payment)
        self.assertTrue(CartItem.objects.exists())

    def test_customer_cart_isolation_and_quantity_updates(self):
        self.login()
        self.client.post(self.add)
        url = reverse("update_quantity", args=[self.dish.pk, "inc"])
        self.assertEqual(self.client.post(url).json()["line_total"], "49.80")
        other = User.objects.create(username="Jamie", email="jamie@example.org")
        session = self.client.session
        session["customer_id"] = other.pk
        session.save()
        self.assertEqual(self.client.post(url).status_code, 409)
        self.assertEqual(self.client.get("/cart/status/").json()["total_qty"], 0)
        self.assertEqual(self.client.post("/checkout/", self.body).status_code, 409)
        self.assertEqual(CartItem.objects.get().quantity, 2)

    def test_guest_conflict_keeps_saved_cart(self):
        from django.contrib.auth.hashers import make_password

        self.customer.password = make_password("testOnly2026")
        self.customer.save()
        self.login()
        self.client.post(self.add)
        self.client.post(reverse("logout"))
        second = Restaurant.objects.create(name="Tea time", rating=4)
        other = Item.objects.create(restaurant=second, name="Coffee", price=15)
        self.client.post(reverse("add_to_cart", args=[other.pk]))
        self.client.post(
            reverse("signin"),
            {
                "email": self.customer.email,
                "password": "testOnly2026",
            },
        )
        self.assertEqual(self.client.session["guest_cart"], {str(other.pk): 1})
        self.assertEqual(
            self.client.get("/cart/status/").json()["items"], [self.dish.pk]
        )

    def test_same_restaurant_cart_merge(self):
        from django.contrib.auth.hashers import make_password

        self.customer.password = make_password("testOnly2026")
        self.customer.save()
        self.login()
        self.client.post(self.add)
        self.client.post(reverse("logout"))
        self.client.post(self.add)
        self.client.post(
            reverse("signin"),
            {
                "email": self.customer.email,
                "password": "testOnly2026",
            },
        )
        self.assertEqual(CartItem.objects.get().quantity, 2)
        self.assertNotIn("guest_cart", self.client.session)

    @override_settings(
        RAZORPAY_KEY_ID="rzp_test_placeholder", RAZORPAY_KEY_SECRET="placeholder"
    )
    @patch("delivery.orders.razorpay.Client")
    def test_callback_preserves_changed_cart(self, gateway):
        self.login()
        self.client.post(self.add)
        client = gateway.return_value
        client.order.create.return_value = {"id": "order_2"}
        response = self.client.post("/checkout/", dict(self.body, mode="razorpay"))
        self.assertEqual(response.json()["amount"], 2490)
        self.client.post(self.add)
        payment = {
            "razorpay_order_id": "order_2",
            "razorpay_payment_id": "pay_2",
            "razorpay_signature": "test",
        }
        client.payment.fetch.return_value = {
            "order_id": "order_2",
            "id": "pay_2",
            "status": "captured",
            "amount": 2490,
            "currency": "INR",
        }
        self.assertEqual(
            self.client.post("/payment-success/", payment).json()["status"], "success"
        )
        self.assertEqual(CartItem.objects.get().quantity, 2)
        self.assertEqual(Order.objects.get().lines.get().quantity, 1)


class ManagerAccessTests(TestCase):
    def test_only_exact_customer_email_granted(self):
        from io import StringIO

        from django.core.management import CommandError, call_command

        user = User.objects.create(username="Dara", email="Dara@example.org")
        with self.assertRaises(CommandError):
            call_command("grant_manager", user.email.lower(), stdout=StringIO())
        call_command("grant_manager", user.email, stdout=StringIO())
        user.refresh_from_db()
        self.assertTrue(user.is_manager)
        call_command("grant_manager", user.email, "--revoke", stdout=StringIO())
        user.refresh_from_db()
        self.assertFalse(user.is_manager)

    def test_admin_does_not_expose_customer_password(self):
        from django.contrib.auth import get_user_model

        staff = get_user_model().objects.create_superuser(
            "staff", "staff@example.org", "testOnly2026"
        )
        user = User.objects.create(
            username="Dara", email="dara@example.org", password="neverShowThis"
        )
        self.client.force_login(staff)
        url = reverse("admin:delivery_user_change", args=[user.pk])
        self.assertNotContains(self.client.get(url), user.password)
        self.assertEqual(
            self.client.post(url, {"password": "changed"}).status_code, 403
        )
