from django.test import TestCase
from .models import Restaurant, Item, User


class StorefrontTests(TestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(
            name="Kitchen", area="South", rating=4.5, cuisine="Pizza"
        )
        self.item = Item.objects.create(
            restaurant=self.restaurant, name="Pizza", price="155.25"
        )

    def register(self, email="guest@example.com"):
        return self.client.post(
            "/signup",
            {
                "username": "admin",
                "password": "Memory test 26",
                "email": email,
                "next": "/cart/",
            },
        )

    def test_search_index_includes_each_menu_without_duplicating_cards(self):
        empty = Restaurant.objects.create(
            name="New Kitchen", area="East", rating=4, cuisine="Indian"
        )
        dish = Item.objects.create(
            restaurant=self.restaurant, name="Cheese & chilli </script>", price="90.50"
        )
        with self.assertNumQueries(1):
            page = self.client.get("/")
        self.assertContains(page, 'class="eatery"', count=2)
        self.assertEqual(page.context["menus"][empty.pk], [])
        self.assertEqual(len(page.context["menus"][self.restaurant.pk]), 2)
        self.assertContains(page, r"Cheese \u0026 chilli \u003C/script\u003E")
        menu = f"/restaurant/{self.restaurant.pk}/view_menu/"
        self.assertContains(self.client.get(menu), f'id="dish-{dish.pk}"')
        preview = self.client.get(
            "/discover/", {"name": "Kitchen", "area": "South", "dish": dish.name}
        )
        self.assertEqual(preview.url, f"{menu}#dish-{dish.pk}")

    def test_guest_and_account(self):
        with self.assertNumQueries(1):
            self.assertContains(self.client.get("/"), "Kitchen")
        self.assertContains(
            self.client.get(f"/restaurant/{self.restaurant.pk}/view_menu/"), "Pizza"
        )
        self.client.post(f"/add-to-cart/{self.item.pk}/")
        self.assertRedirects(self.register(), "/cart/")
        self.assertContains(self.client.get("/cart/"), "155.25")
        self.assertFalse(User.objects.get().is_manager)
        self.assertRedirects(self.client.get("/admin_home/"), "/")
        self.client.post("/logout/")
        self.assertNotContains(self.client.get("/cart/"), "155.25")
        self.register("other@example.com")
        self.assertNotContains(self.client.get("/cart/"), "155.25")
        self.client.post("/logout/")
        response = self.client.post(
            "/signin",
            {
                "email": "guest@example.com",
                "password": "Memory test 26",
                "next": "https://example.org/",
            },
        )
        self.assertRedirects(response, "/customer/")
        self.assertContains(self.client.get("/cart/"), "155.25")

    def test_missing_password_and_duplicate_email(self):
        self.assertContains(self.client.post("/signin", {}), "required")
        self.register()
        self.client.post("/logout/")
        self.assertContains(self.register("GUEST@example.com"), "already registered")

    def test_preview_links(self):
        self.assertRedirects(
            self.client.get("/discover/", {"name": "Kitchen", "area": "South"}),
            f"/restaurant/{self.restaurant.pk}/view_menu/",
        )
        self.assertEqual(self.client.get("/ready/").status_code, 204)
