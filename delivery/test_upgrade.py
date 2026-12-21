from io import StringIO

from django.contrib.auth.hashers import make_password
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from .models import User


class LegacyAccountUpgradeTests(TransactionTestCase):
    def test_accounts_and_cart_survive_upgrade_with_explicit_manager_grant(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        legacy = [("delivery", "0021_alter_item_name")]
        password = "sample-password"
        try:
            executor.migrate(legacy)
            old = executor.loader.project_state(legacy).apps
            users = old.get_model("delivery", "User").objects
            customer, manager = [
                users.create(
                    username=name,
                    email=f"{name}@example.com",
                    password=make_password(password),
                )
                for name in ("customer", "admin")
            ]
            restaurant = old.get_model("delivery", "Restaurant").objects.create(
                name="Sample Cafe", rating=4
            )
            dish = old.get_model("delivery", "Item").objects.create(
                restaurant=restaurant, name="Masala dosa", price=119.50, nonVeg=False
            )
            cart = old.get_model("delivery", "Cart").objects.create(
                customer=customer, restaurant=restaurant
            )
            old.get_model("delivery", "CartItem").objects.create(
                cart=cart, item=dish, quantity=2
            )
        finally:
            MigrationExecutor(connection).migrate(latest)

        for person in (customer, manager):
            upgraded = User.objects.get(pk=person.pk)
            self.assertEqual(upgraded.password, person.password)
            self.assertFalse(upgraded.is_manager)
            response = self.client.post(
                "/signin", {"email": person.email, "password": password}
            )
            self.assertRedirects(response, "/customer/")
            self.assertRedirects(self.client.get("/admin_home/"), "/")
            if person == customer:
                self.assertContains(self.client.get("/cart/"), dish.name)
                self.assertEqual(upgraded.cart.total_price(), 239)
            self.client.post("/logout/")

        call_command("grant_manager", manager.email, stdout=StringIO())
        response = self.client.post(
            "/signin", {"email": manager.email, "password": password}
        )
        self.assertRedirects(response, "/admin_home/")
