from io import StringIO

from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import TestCase

from .management.commands.curate_menu import OLD_COVER, OLD_PHOTO
from .models import Item, Restaurant
from .templatetags.food import photo


class DemoMenuTests(TestCase):
    def run_command(self, name, **kwargs):
        output = StringIO()
        call_command(name, stdout=output, **kwargs)
        return output.getvalue()

    def legacy(self):
        r = Restaurant.objects.create(
            name="Pizza Hut",
            area="Whitefield",
            cuisine="Pizza",
            rating=4,
            picture=OLD_COVER,
            location_url="https://maps.google.com",
        )
        return r.items.create(
            name="Special Dish",
            price=249,
            description="Signature Pizza dish",
            nonVeg=True,
            picture=OLD_PHOTO,
        )

    def test_seed_idempotent(self):
        self.run_command("seed_data", dry_run=True)
        self.assertFalse(Restaurant.objects.exists())
        self.assertIn("40 restaurants and 160 dishes", self.run_command("seed_data"))
        self.assertIn("Added 0 restaurants", self.run_command("seed_data"))
        self.assertIn("Upgraded 0 menus", self.run_command("curate_menu"))
        self.assertEqual(len({photo(r) for r in Restaurant.objects.all()}), 40)
        self.assertNotContains(self.client.get("/"), "Brand photo")
        for r in Restaurant.objects.prefetch_related("items"):
            self.assertEqual(len({i.name for i in r.items.all()}), 4)
            self.assertTrue(finders.find(r.picture))
            for item in r.items.all():
                self.assertTrue(finders.find(item.picture))

    def test_upgrade_keeps_ids_and_customer_supplied_dishes(self):
        item = self.legacy()
        custom = item.restaurant.items.create(
            name="House special",
            description="Seasonal",
            price=185,
            picture="https://example.com/meals",
        )
        self.assertIn("Would upgrade 1", self.run_command("curate_menu", dry_run=True))
        item.refresh_from_db()
        self.assertEqual(item.name, "Special Dish")
        self.assertIn("Upgraded 1", self.run_command("curate_menu"))
        self.assertIn("Upgraded 0", self.run_command("curate_menu"))
        item.refresh_from_db()
        self.assertEqual(item.name, "Smoky chicken pizza")
        self.assertEqual(Item.objects.count(), 5)
        custom.refresh_from_db()
        self.assertEqual(custom.name, "House special")

    def test_customised_fixture_skipped(self):
        item = self.legacy()
        item.price = 250
        item.save()
        self.assertIn("Upgraded 0", self.run_command("curate_menu"))
        self.assertEqual(Item.objects.count(), 1)

    def test_merge_preserves_real_menu_and_is_repeatable(self):
        item = self.legacy()
        restaurant = item.restaurant
        restaurant.picture = "https://example.org/original.jpg"
        restaurant.save()
        custom = restaurant.items.create(
            name=" Smoky CHICKEN Pizza! ", price=175, description="Original"
        )
        self.run_command("merge_catalog")
        self.assertEqual(Restaurant.objects.count(), 1)
        self.assertEqual(Item.objects.count(), 2)
        self.run_command("merge_catalog", apply=True)
        item.refresh_from_db()
        custom.refresh_from_db()
        restaurant.refresh_from_db()
        self.assertEqual(restaurant.picture, "https://example.org/original.jpg")
        self.assertEqual(custom.price, 175)
        self.assertEqual(item.name, "Olive & mushroom pizza")
        self.assertEqual(restaurant.items.count(), 4)
        self.assertIn(
            "0 new restaurants, 0 new dishes, 0 seed placeholders",
            self.run_command("merge_catalog", apply=True),
        )

    def test_merge_keeps_saved_placeholder_and_original_locations(self):
        from .models import Cart, CartItem, User

        item = self.legacy()
        cart = Cart.objects.create(
            customer=User.objects.create(email="test@example.org"),
            restaurant=item.restaurant,
        )
        CartItem.objects.create(cart=cart, item=item)
        original = Restaurant.objects.create(
            name="Burger King", area="Gandhi Bazaar", cuisine="Burgers", rating=4
        )
        self.run_command("merge_catalog", apply=True)
        self.assertEqual(cart.cart_items.get().item.name, "Special Dish")
        self.assertEqual(Restaurant.objects.filter(name="Burger King").count(), 1)
        self.assertEqual(original.items.count(), 4)
