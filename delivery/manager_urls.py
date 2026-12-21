from django.urls import path

from . import management_views as views

urlpatterns = [
    path("admin_home/", views.admin_home, name="admin_home"),
    path("show_restaurant", views.show_restaurant, name="show_restaurant"),
    path("add_restaurant", views.restaurant_editor, name="add_restaurant"),
    path(
        "restaurant/<int:restaurant_id>/update_restaurant/",
        views.restaurant_editor,
        name="update_restaurant",
    ),
    path(
        "restaurant/<int:restaurant_id>/delete_restaurant/",
        views.delete_restaurant,
        name="delete_restaurant",
    ),
    path(
        "restaurant/<int:restaurant_id>/open_update_menu/",
        views.open_update_menu,
        name="open_update_menu",
    ),
    path(
        "restaurant/<int:restaurant_id>/update_menu/",
        views.menu_editor,
        name="update_menu",
    ),
    path("menu/edit/<int:item_id>/", views.menu_editor, name="edit_menu_item"),
    path("menu/delete/<int:item_id>/", views.delete_menu_item, name="delete_menu_item"),
]
