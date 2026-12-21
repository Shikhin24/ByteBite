from django.urls import include, path
from . import accounts, photos, views

urlpatterns = [
    path("", views.index, name="index"),
    path("customer/", views.index, name="customer_home"),
    path("signin", accounts.login_page, name="signin"),
    path("signup", accounts.login_page, {"register": True}, name="signup"),
    path("logout/", accounts.logout_view, name="logout"),
    path("profile/", accounts.profile, name="profile"),
    path(
        "restaurant/<int:restaurant_id>/view_menu/", views.view_menu, name="view_menu"
    ),
    path("discover/", views.discover, name="discover"),
    path("photos/<uuid:photo_id>.webp", photos.serve, name="catalog_photo"),
    path("ready/", views.ready, name="ready"),
    path("", include("delivery.manager_urls")),
    path("", include("delivery.order_urls")),
]
