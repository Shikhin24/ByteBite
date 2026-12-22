"""One-time, repeatable reconciliation of ByteBite's original Bengaluru menu."""

import re
from collections import defaultdict
from urllib.parse import urlencode

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from delivery.models import CartItem, Item, Restaurant

from .curate_menu import OLD_PHOTO
from .seed_data import CATALOG, DISHES


def key(name):
    return re.sub(r"[\W_]+", "", name.casefold())


# Reuse these menu templates at existing venues. Never rename or relocate a venue.
PREFER_ORIGINAL = {
    "Burger King": ("Burger King", "Gandhi Bazaar"),
    "Chicken County": ("Chicken County", "Majestic"),
    "SLV": ("SLV Corner", "Basavanagudi"),
    "Hyderabadi Biryani House": ("Hyderabadi Biryani Hotel", "Sampige Road"),
}
# A shorter or branded name on an existing menu can describe the same dish.
EQUIVALENTS = {
    "Domino's Pizza": {"paneerpizza": "Indi Tandoori Paneer"},
    "McDonald's": {"tikki": "McAloo Tikki Burger"},
    "Leon Grill": {"peri": "Half Peri Peri Chicken"},
}


class Command(BaseCommand):
    help = "Preview missing catalog entries. Supply --apply to commit the merge."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        venues = {}
        menus = defaultdict(dict)
        for venue in Restaurant.objects.select_for_update().order_by("pk"):
            identity = key(venue.name), key(venue.area)
            if identity in venues:
                raise CommandError(
                    "Duplicate restaurant and area. Review before merging."
                )
            venues[identity] = venue
        for item in Item.objects.select_for_update().order_by("pk"):
            menu = menus[item.restaurant_id]
            if key(item.name) in menu:
                raise CommandError(
                    f"Duplicate dish at restaurant {item.restaurant_id}."
                )
            menu[key(item.name)] = item

        saved = set(CartItem.objects.values_list("item_id", flat=True))
        new_venues, additions, replacements = [], [], []
        plans = list(CATALOG)
        # A separate original business in Indiranagar with its own menu and photo.
        if ("sriudupipark", "indiranagar") in venues:
            plans.append(
                (
                    "Sri Udupi Park",
                    "Indiranagar",
                    "Pure Veg",
                    4,
                    "dosa",
                    "masala plain rice rava",
                )
            )
        for name, area, cuisine, rating, cover, codes in plans:
            venue = venues.get((key(name), key(area)))
            if venue is None and name in PREFER_ORIGINAL:
                original, locality = PREFER_ORIGINAL[name]
                venue = venues.get((key(original), key(locality)))
            if venue is None:
                location = urlencode({"api": 1, "query": f"{name}, {area}, Bengaluru"})
                venue = Restaurant(
                    name=name,
                    area=area,
                    cuisine=cuisine,
                    rating=rating,
                    picture=f"food/{cover}.webp",
                    location_url=f"https://www.google.com/maps/search/?{location}",
                )
                new_venues.append(venue)
            menu = menus[venue.pk] if venue.pk else {}
            placeholder = menu.get("specialdish")
            if placeholder and not (
                placeholder.name == "Special Dish"
                and placeholder.price == 249
                and placeholder.picture == OLD_PHOTO
                and placeholder.description
                == f"Signature {venue.cuisine.split(',')[0]} dish"
                and placeholder.pk not in saved
            ):
                placeholder = None
            for code in codes.split():
                data = DISHES[code]
                alias = EQUIVALENTS.get(name, {}).get(code)
                if key(data["name"]) in menu or (alias and key(alias) in menu):
                    continue
                if placeholder:
                    for field, value in data.items():
                        setattr(placeholder, field, value)
                    replacements.append(placeholder)
                    placeholder = None
                else:
                    additions.append(Item(restaurant=venue, **data))
                menu[key(data["name"])] = True

        if options["apply"]:
            Restaurant.objects.bulk_create(new_venues)
            Item.objects.bulk_update(
                replacements, ["name", "description", "price", "picture", "nonVeg"]
            )
            Item.objects.bulk_create(additions)
        action = "Applied" if options["apply"] else "Preview"
        self.stdout.write(
            f"{action}: {len(new_venues)} new restaurants, {len(additions)} new dishes, "
            f"{len(replacements)} seed placeholders upgraded."
        )
