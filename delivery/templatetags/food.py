import re
from urllib.parse import parse_qs, urlencode, urlsplit

from django import template
from django.templatetags.static import static

register = template.Library()
TYPES = {
    "Biryani": ("biryani",),
    "Pizza": ("pizza",),
    "Burgers": ("burger", "truffle", "american", "fast food"),
    "South Indian": ("south indian", "pure veg", "dosa"),
    "Chinese": ("chinese", "asian", "noodle"),
    "Grill": ("grill", "bbq", "fried chicken"),
    "Italian": ("italian", "pasta"),
    "Healthy": ("healthy", "salad"),
    "Mexican": ("mexican", "taco"),
    "North Indian": ("north indian", "andhra", "curry"),
}
PHOTOS = dict(
    zip(
        TYPES,
        [
            "biryani",
            "pizza",
            "burger",
            "dosa",
            "noodles",
            "grill",
            "pasta",
            "healthy",
            "taco",
            "curry",
        ],
    )
)


def category(obj):
    text = (obj.cuisine + " " + obj.name).lower()
    return next(
        (group for group, words in TYPES.items() if any(w in text for w in words)),
        "Other",
    )


@register.simple_tag
def food_image(group, folder="food"):
    return static(folder + "/" + PHOTOS.get(group, "rice") + ".webp")


@register.simple_tag
def photo(obj):
    image = obj.picture or ""
    if image.startswith("https://") and not image.startswith(
        (
            "https://images.unsplash.com/photo-1600891964599-f61ba0e24092",
            "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe",
        )
    ):
        return image
    if image.startswith("food/") and image.split("/")[-1] in {
        f"{name}.webp"
        for name in [*PHOTOS.values(), "rice", "indian", "burger2", "pizza2", "chicken"]
    }:
        return static("food/" + image.split("/")[-1])
    restaurant = obj if hasattr(obj, "cuisine") else obj.restaurant
    group = category(restaurant)
    if "fried chicken" in restaurant.cuisine.lower():
        return static("food/chicken.webp")
    if restaurant.pk % 2 and group in ("Pizza", "Burgers", "North Indian", "Chinese"):
        alternative = {
            "Pizza": "pizza2",
            "Burgers": "burger2",
            "North Indian": "indian",
            "Chinese": "rice",
        }
        return static("food/" + alternative[group] + ".webp")
    return food_image(group)


@register.simple_tag
def place_id(restaurant):
    """Use only explicit manager-supplied branch IDs, never the first name match."""
    url = urlsplit(restaurant.location_url or "")
    if url.hostname not in {"google.com", "maps.google.com", "www.google.com"}:
        return ""
    value = parse_qs(url.query).get("query_place_id", [""])[0]
    return value if re.fullmatch(r"[A-Za-z0-9_-]{8,255}", value) else ""


@register.simple_tag
def map_url(restaurant):
    link = (restaurant.location_url or "").strip()
    parts = urlsplit(link)
    if (
        parts.scheme == "https"
        and parts.hostname
        in {
            "google.com",
            "maps.google.com",
            "www.google.com",
            "maps.app.goo.gl",
            "goo.gl",
        }
        and (parts.query or parts.path.rstrip("/") not in ("", "/maps"))
    ):
        return link
    query = urlencode(
        {"api": 1, "query": f"{restaurant.name}, {restaurant.area}, Bengaluru"}
    )
    return f"https://www.google.com/maps/search/?{query}"
