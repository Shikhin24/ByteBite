from django.test import TestCase
from django.urls import reverse

from .models import AdminActivity, Restaurant, User


class ManagerTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create(
            username="Editor", email="edit@example.com", is_manager=True
        )
        session = self.client.session
        session["customer_id"] = self.manager.pk
        session.save()
        self.data = dict(
            name="The Table",
            area="MG Road",
            picture="https://example.com/dish.jpg",
            cuisine="South Indian",
            rating=4,
        )
        self.r = Restaurant.objects.create(**self.data)
        self.dish = dict(
            name="Dosa",
            description="Thin and crisp",
            price="80.25",
            picture=self.r.picture,
        )

    def test_editor_prefills_and_saves(self):
        url = reverse("update_restaurant", args=[self.r.pk])
        self.assertContains(self.client.get(url), 'value="The Table"')
        self.assertRedirects(
            self.client.post(url, dict(self.data, area="CBD")),
            reverse("show_restaurant"),
        )
        self.r.refresh_from_db()
        self.assertEqual(self.r.area, "CBD")
        self.assertEqual(AdminActivity.objects.count(), 1)
        self.assertContains(self.client.get(reverse("admin_home")), "The Table")

    def test_bundled_image_can_be_retained(self):
        self.r.picture = "food/dosa.webp"
        self.r.save()
        url = reverse("update_restaurant", args=[self.r.pk])
        self.assertRedirects(
            self.client.post(url, self.data), reverse("show_restaurant")
        )
        self.r.refresh_from_db()
        self.assertEqual(self.r.picture, "food/dosa.webp")

    def test_manager_flag_checked_after_login(self):
        self.manager.is_manager = False
        self.manager.save()
        url = reverse("delete_restaurant", args=[self.r.pk])
        self.assertRedirects(
            self.client.post(url), reverse("index"), fetch_redirect_response=False
        )
        self.assertTrue(Restaurant.objects.filter(pk=self.r.pk).exists())

    def test_validation(self):
        for change in (
            dict(rating="NaN"),
            dict(name="the table"),
            dict(location_url="ftp://example.com"),
        ):
            response = self.client.post(
                reverse("add_restaurant"), dict(self.data, **change)
            )
            self.assertTrue(response.context["form"].errors)
        self.assertEqual(Restaurant.objects.count(), 1)
        url = reverse("update_menu", args=[self.r.pk])
        response = self.client.post(url, dict(self.dish, price="-1"))
        self.assertIn("price", response.context["form"].errors)

    def test_menu_maintenance(self):
        url = reverse("update_menu", args=[self.r.pk])
        menu = reverse("open_update_menu", args=[self.r.pk])
        self.assertRedirects(self.client.post(url, self.dish), menu)
        self.assertContains(self.client.get(menu), "Dosa")
        self.assertContains(
            self.client.post(url, dict(self.dish, name="dosa")), "already on the menu"
        )
        dish = self.r.items.get()
        edit = reverse("edit_menu_item", args=[dish.pk])
        self.assertRedirects(
            self.client.post(edit, dict(self.dish, name="Masala dosa")), menu
        )
        remove = reverse("delete_menu_item", args=[dish.pk])
        self.assertEqual(self.client.get(remove).status_code, 405)
        self.assertRedirects(self.client.post(remove), menu)
        self.assertFalse(self.r.items.exists())
        self.assertEqual(AdminActivity.objects.count(), 3)

    def test_restaurant_removal_requires_post(self):
        url = reverse("delete_restaurant", args=[self.r.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(self.client.post(url), reverse("show_restaurant"))
        self.assertFalse(Restaurant.objects.exists())
