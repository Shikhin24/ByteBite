from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase, override_settings

from .models import Restaurant, User
from .templatetags.food import map_url, place_id


class PreviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager = User.objects.create(
            email="m@example.org",
            username="Manager",
            password=make_password("local-test-91"),
            is_manager=True,
        )
        cls.customer = User.objects.create(
            email="c@example.org", username="Guest", password=make_password(None)
        )

    def test_login_creates_one_fresh_session_and_rotates_existing_sessions(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        login = {"email": self.manager.email, "password": "local-test-91"}
        with CaptureQueriesContext(connection) as queries:
            result = self.client.post("/signin", login)
        self.assertRedirects(result, "/admin_home/", fetch_redirect_response=False)
        self.assertFalse(any(q["sql"].startswith("UPDATE") for q in queries))
        old = self.client.session.session_key
        self.client.post("/signin", login)
        self.assertNotEqual(old, self.client.session.session_key)
        stale = Client()
        stale.cookies["sessionid"] = old
        self.assertRedirects(stale.get("/admin_home/"), "/")

    def test_no_demo_roles_outside_preview(self):
        self.assertNotContains(self.client.get("/signin"), "Try the preview")
        self.assertEqual(
            self.client.post("/signin", {"demo": "admin"}).status_code, 200
        )
        self.assertNotIn("customer_id", self.client.session)

    def test_legacy_login_requires_exact_case_only_for_ambiguous_addresses(self):
        login = {"email": "M@EXAMPLE.ORG", "password": "local-test-91"}
        self.assertRedirects(self.client.post("/signin", login), "/admin_home/")
        self.client.post("/logout/")
        User.objects.create(
            username="Other", email="M@example.org", password=make_password(None)
        )
        self.assertEqual(self.client.post("/signin", login).status_code, 200)
        self.assertNotIn("customer_id", self.client.session)
        login["email"] = self.manager.email
        self.assertRedirects(self.client.post("/signin", login), "/admin_home/")

    def test_demo_roles_and_logout(self):
        with self.settings(
            PREVIEW_USERS={"admin": self.manager.pk, "customer": self.customer.pk}
        ):
            self.assertContains(self.client.get("/signin"), "Try the preview")
            self.assertRedirects(
                self.client.post("/signin", {"demo": "admin"}), "/admin_home/"
            )
            self.client.post("/logout/")
            self.assertRedirects(self.client.get("/admin_home/"), "/")
            self.assertRedirects(
                self.client.post("/signin", {"demo": "customer", "next": "/cart/"}),
                "/cart/",
            )
            self.assertRedirects(self.client.get("/admin_home/"), "/")
            self.assertEqual(
                Client(enforce_csrf_checks=True)
                .post("/signin", {"demo": "admin"})
                .status_code,
                403,
            )

    def test_regular_manager_login(self):
        response = self.client.post(
            "/signin", {"email": self.manager.email, "password": "local-test-91"}
        )
        self.assertRedirects(response, "/admin_home/")

    @override_settings(MAPS_BROWSER_KEY="test-browser-key")
    def test_branch_selection(self):
        r = Restaurant.objects.create(
            name="A & B",
            area="JP Nagar",
            cuisine="Pizza",
            rating=4,
            location_url="https://maps.google.com",
        )
        self.assertIn("A+%26+B%2C+JP+Nagar", map_url(r))
        self.assertFalse(place_id(r))
        r.location_url = map_url(r) + "&query_place_id=ChIJsample123"
        r.save()
        self.assertContains(self.client.get("/"), 'data-place="ChIJsample123"')
        self.assertContains(
            self.client.get(f"/restaurant/{r.pk}/view_menu/"),
            'data-place="ChIJsample123"',
        )
        r.location_url = "https://example.org/?query_place_id=ChIJsample123"
        self.assertFalse(place_id(r))
