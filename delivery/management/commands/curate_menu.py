"""Opt in to upgrading untouched original seed fixtures without replacing cart references."""

from django.core.management.base import BaseCommand
from django.db import transaction

from delivery.models import Item, Restaurant
from .seed_data import CATALOG, DISHES

OLD_COVER = "https://images.unsplash.com/photo-1600891964599-f61ba0e24092"
OLD_PHOTO = "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe"


class Command(BaseCommand):
    help = "Upgrade only unchanged seed listings with their original Special Dish."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List eligible restaurants without writing.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        upgraded = 0
        for name, area, cuisine, rating, cover, codes in CATALOG:
            restaurant = (
                Restaurant.objects.select_for_update()
                .filter(
                    name=name,
                    area=area,
                    cuisine=cuisine,
                    rating=rating,
                    picture=OLD_COVER,
                    location_url="https://maps.google.com",
                )
                .first()
            )
            if not restaurant:
                continue
            rows = list(
                restaurant.items.select_for_update().filter(
                    name="Special Dish",
                    price=249,
                    description=f"Signature {cuisine} dish",
                    picture=OLD_PHOTO,
                    nonVeg=cuisine
                    not in ("Pure Veg", "South Indian", "Healthy", "Italian (Veg)"),
                )[:2]
            )
            if len(rows) != 1:
                continue
            # Skip a listing on any name conflict rather than overwriting a custom dish.
            menu = [DISHES[code] for code in codes.split()]
            existing = {
                title.casefold()
                for title in restaurant.items.values_list("name", flat=True)
            }
            if any(entry["name"].casefold() in existing for entry in menu):
                continue
            self.stdout.write(f"{name} · {area}")
            upgraded += 1
            if options["dry_run"]:
                continue
            restaurant.items.filter(pk=rows[0].pk).update(**menu[0])
            Item.objects.bulk_create(
                [Item(restaurant=restaurant, **entry) for entry in menu[1:]]
            )
            restaurant.picture = f"food/{cover}.webp"
            restaurant.save(update_fields=["picture"])
        action = "Would upgrade" if options["dry_run"] else "Upgraded"
        self.stdout.write(f"{action} {upgraded} menus.")
