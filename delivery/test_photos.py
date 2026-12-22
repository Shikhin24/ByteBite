from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .models import CatalogPhoto, Restaurant, User


def sample():
    file = BytesIO()
    Image.new("RGB", (1300, 900), "orange").save(file, "JPEG")
    return SimpleUploadedFile("sample.jpg", file.getvalue(), content_type="image/jpeg")


class PhotoTests(TestCase):
    def setUp(self):
        self.data = dict(name="Photo Kitchen", area="Test", cuisine="Grill", rating=4)
        session = self.client.session
        session["customer_id"] = User.objects.create(
            username="Cook", email="cook@example.org", is_manager=True
        ).pk
        session.save()

    def test_upload_keep_replace_link_and_cleanup(self):
        url = reverse("add_restaurant")
        response = self.client.post(
            url, {**self.data, "photo_source": "upload", "photo_file": sample()}
        )
        self.assertEqual(response.status_code, 302)
        r = Restaurant.objects.get()
        old = r.picture
        image = self.client.get(old)
        self.assertEqual(image["Content-Type"], "image/webp")
        self.assertLessEqual(Image.open(BytesIO(image.content)).width, 1000)
        self.assertContains(self.client.get("/"), old)
        edit = reverse("update_restaurant", args=[r.pk])
        self.client.post(edit, {**self.data, "photo_source": "keep"})
        r.refresh_from_db()
        self.assertEqual(r.picture, old)
        self.client.post(
            edit, {**self.data, "photo_source": "upload", "photo_file": sample()}
        )
        r.refresh_from_db()
        self.assertNotEqual(r.picture, old)
        self.assertEqual(self.client.get(old).status_code, 404)
        link = "https://lh3.googleusercontent.com/photo-test"
        self.client.post(edit, {**self.data, "photo_source": "url", "picture": link})
        r.refresh_from_db()
        self.assertEqual(r.picture, link)
        self.assertFalse(CatalogPhoto.objects.exists())

    def test_dish_upload_and_remove(self):
        r = Restaurant.objects.create(**self.data)
        response = self.client.post(
            reverse("update_menu", args=[r.pk]),
            dict(
                name="Kebab",
                description="Paneer",
                price=80,
                photo_source="upload",
                photo_file=sample(),
            ),
        )
        self.assertEqual(response.status_code, 302)
        self.assertContains(
            self.client.get(reverse("view_menu", args=[r.pk])), r.items.get().picture
        )
        r.delete()
        self.assertFalse(CatalogPhoto.objects.exists())

    def test_new_restaurant_and_dishes_keep_credits_outside_photos(self):
        from .templatetags.food import VENUES

        def picture(source):
            if source == "upload":
                return {"photo_source": source, "photo_file": sample()}
            return {"photo_source": source, "picture": VENUES["vidyarthi bhavan"]}

        for source in ("upload", "url"):
            name = f"Kitchen {source}"
            response = self.client.post(
                reverse("add_restaurant"),
                {**self.data, "name": name, **picture(source)},
            )
            self.assertEqual(response.status_code, 302)
            restaurant = Restaurant.objects.get(name=name)
            response = self.client.post(
                reverse("update_menu", args=[restaurant.pk]),
                dict(name="Dosa", description="Plain", price=80, **picture(source)),
            )
            self.assertEqual(response.status_code, 302)
            dish = restaurant.items.get()
            menu = reverse("view_menu", args=[restaurant.pk])
            for path in ("/", menu):
                page = self.client.get(path)
                self.assertEqual(page.status_code, 200)
                main, rest = page.content.decode().split("<footer", 1)
                footer, credits = rest.split("</footer>", 1)
                self.assertNotIn('class="photo-credit"', footer)
                self.assertNotIn("Sarvagnya", footer)
                self.assertIn(restaurant.picture, main)
                if path == menu:
                    self.assertIn(dish.picture, main)
                self.assertNotIn("photo-credit", main)
                self.assertNotIn("Brand photo", main)
                if source == "url":
                    self.assertIn("Sarvagnya", credits)

    def test_maps_photo_extracted_for_restaurants_and_dishes(self):
        for folder in ("gps-cs-s", "p"):
            url = (
                "https://www.google.com/maps/place/Example/data=!3m6!1sABC"
                f"!6shttps:%2F%2Flh3.googleusercontent.com%2F{folder}%2Fabc-123%3Dw203-h152-k-no!7i3264"
            )
            photo = {"photo_source": "url", "picture": url}
            response = self.client.post(
                reverse("add_restaurant"), {**self.data, **photo, "area": folder}
            )
            self.assertEqual(response.status_code, 302)
            restaurant = Restaurant.objects.get(area=folder)
            self.assertEqual(
                restaurant.picture,
                f"https://lh3.googleusercontent.com/{folder}/abc-123=w960-h720-k-no",
            )
            self.client.post(
                reverse("update_menu", args=[restaurant.pk]),
                dict(name="Dosa", description="Plain", price=80, **photo),
            )
            self.assertEqual(restaurant.items.get().picture, restaurant.picture)

    def test_invalid_inputs(self):
        for data in [
            dict(photo_source="url", picture="https://www.google.com/maps/place/Cafe"),
            dict(
                photo_source="url",
                picture="https://www.google.com/maps/!6shttps://example.org/p/test",
            ),
            dict(photo_source="url", picture="https://maps.app.goo.gl/test"),
            dict(
                photo_source="upload",
                photo_file=SimpleUploadedFile("x.jpg", b"not an image"),
            ),
            dict(photo_source="upload"),
            dict(photo_source="keep"),
        ]:
            response = self.client.post(
                reverse("add_restaurant"), {**self.data, **data}
            )
            self.assertTrue(response.context["form"].errors)
        self.assertFalse(CatalogPhoto.objects.exists())
        self.assertFalse(Restaurant.objects.exists())
