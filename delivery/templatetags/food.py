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


# The original catalog's brand images are illustrative, not branch confirmations.
VENUES = {
    "domino's pizza": "https://www.joonsquare.com/usermanage/image/business/domino-s-pizza-bengaluru-urban-15-18292/domino-s-pizza-bengaluru-urban-15-domino-s-pizza-yelachenahalli-1.jpg",
    "pizza hut": "https://dineout-media-assets.swiggy.com/swiggy/image/upload/fl_lossy%2Cf_auto%2Cq_auto/v1682713877/1f284bfd35d43390bac3e95b949ed442.jpg",
    "la pino'z pizza": "https://b.zmtcdn.com/data/reviews_photos/66d/4695ea0d6a3080789cec8be8dfb2466d_1717645520.jpg",
    "onesta": "https://dineout-media-assets.swiggy.com/swiggy/image/upload/fl_lossy%2Cf_auto%2Cq_auto%2Cw_600%2Ch_468/v1660828449/kbehovya7lxybzgnmntr.jpg",
    "little italy": "https://b.zmtcdn.com/data/pictures/0/50620/c53a7b8b870577fcd95c0b527e743899.jpg",
    "leon grill": "https://www.sheknowsgrub.com/wp-content/uploads/2016/12/IMG_2619-940x649.jpg",
    "california burrito": "https://b.zmtcdn.com/data/pictures/5/18011635/90432106e4781d0df45d62541c296323.jpg",
    "kfc": "https://b.zmtcdn.com/data/pictures/7/50577/aa2393ece1c0f2d00025723a7001c0d8.jpg",
    "empire restaurant": "https://b.zmtcdn.com/data/pictures/2/50472/135afb1e3ca835aad19b3cf84a69eecf.png",
    "meghana foods": "https://b.zmtcdn.com/data/pictures/9/51639/e411c5b16407af86cf4b369916bb833c.jpeg?crop=960%3A500%3B%2A%2C%2A&fit=around%7C960%3A500",
    "nandhana palace": "https://dineout-media-assets.swiggy.com/swiggy/image/upload/fl_lossy%2Cf_auto%2Cq_auto%2Cw_600%2Ch_468/v1693354032/837e3fc6abbd4557fb809e0dfd3e8dd8.jpg",
    "chicken county": "https://b.zmtcdn.com/data/pictures/3/19248203/4547f86287c947c1c6a28e9daa251a97.jpg",
    "mtr": "https://media.newindianexpress.com/newindianexpress%2F2024-01%2Fde50c681-999d-40c5-a7de-e46115492d72%2FA_century_of_taste.jpg",
    "nagarjuna": "https://b.zmtcdn.com/data/pictures/9/50709/5d6cfff591c8ea20d7c927836422e5d3.jpg?crop=750%3A500%3B%2A%2C%2A&fit=around%7C750%3A500",
    "taaza thindi": "https://dynamic-media-cdn.tripadvisor.com/media/photo-o/09/81/82/2c/taaza-thindi.jpg?h=1200&s=1&w=1200",
    "adiga's": "https://m.economictimes.com/thumb/msid-54203444%2Cwidth-1200%2Cheight-1200%2Cresizemode-4%2Cimgsize-99058/private-equity-fund-nsr-likely-to-buy-out-adigas-restaurant-chain.jpg",
    "veena stores": "https://dynamic-media-cdn.tripadvisor.com/media/photo-o/2b/75/47/71/caption.jpg?h=1400&s=1&w=1400",
    "mainland china": "https://image3.mouthshut.com/images/Restaurant/Photo/-26915_171284.jpg",
    "beijing bites": "https://dineout-media-assets.swiggy.com/swiggy/image/upload/fl_lossy%2Cf_auto%2Cq_auto%2Cw_600%2Ch_468/v1661468042/skzv0zirnqp0znnolryx.jpg",
    "chung wah": "https://b.zmtcdn.com/data/pictures/4/50274/14a9dd1959043518284760fd6672394c.jpg",
    "mamagoto": "https://assets.architecturaldigest.in/photos/600839821b516d492c3aa8b1/master/w_1024%2Cc_limit/Mamagoto-1.jpg",
    "wow! china": "https://media-assets.swiggy.com/swiggy/image/upload/fl_lossy%2Cf_auto%2Cq_auto%2Cw_300%2Ch_300%2Cc_fit/FOOD_CATALOG/IMAGES/CMS/2026/4/14/bb7a97d3-cad8-4c97-a0c5-ce1d093e9174_7ce9fc9a-b62b-4038-b147-fbc0f72e76b9.png",
    "barbeque nation": "https://dt4l9bx31tioh.cloudfront.net/eazymedia/restaurant/334443/restaurant020250306091252.jpg?height=436&mode=crop&width=750",
    "absolute barbeques": "https://cdn.venuelook.com/uploads/space_14954/1535975160_595x400.png",
    "smoke house deli": "https://b.zmtcdn.com/data/pictures/8/55788/e5a10e049e0f2bfb31cd1b6823336884.jpg",
    "the black pearl": "https://blackpearlmarathahalli.com/wp-content/uploads/2022/02/home_galllery2.jpg",
    "punjabi rasoi": "https://image3.mouthshut.com/images/imagesp/925995610s.png",
    "eatfit": "https://b.zmtcdn.com/data/pictures/3/18548293/4cb4ce4ce487f8da8d59bbebd65f4dcc.jpg",
    "freshmenu": "https://b.zmtcdn.com/data/pictures/3/18089693/2cf7f549d8dbb5a6fd70aaff3d549d62_o2_featured_v2.jpg?crop=960%3A500%3B%2A%2C%2A&fit=around%7C960%3A500",
    "biryani zone": "https://dynamic-media-cdn.tripadvisor.com/media/photo-o/0a/5f/93/39/main-entrance.jpg?h=-1&s=1&w=1200",
    "paradise biryani": "https://www.paradisefoodcourt.in/images/gallery/restaurants/electronic_city/24.jpg",
    "hyderabadi biryani house": "https://b.zmtcdn.com/data/pictures/2/19772012/49799ba678542b201555cfab4ada4a92.jpg?crop=960%3A500%3B%2A%2C%2A&fit=around%7C960%3A500",
    "mcdonald's": "https://restaurantindia.s3.ap-south-1.amazonaws.com/s3fs-public/2019-08/shutterstock_1181606473.jpg",
    "burger king": "https://dynamic-media-cdn.tripadvisor.com/media/photo-o/0e/01/8d/17/good-service-for-a-change.jpg?w=900&h=-1&s=1",
    "truffles": "https://b.zmtcdn.com/data/pictures/9/18631839/048ffe65f5e8457915ffd7a0976558ce.jpg",
    "ctr": "https://upload.wikimedia.org/wikipedia/commons/1/18/SriSagara_Hotel_or_CTR_or_Central_Tiffin_Rooms%2C_Malleshwaram%2C_Bengaluru.webp",
    "vidyarthi bhavan": "https://upload.wikimedia.org/wikipedia/commons/9/9d/VidyarthiBhavanEntrance.jpg",
}


@register.simple_tag
def venue_backup(venue, primary):
    """Keep an owner's link first and retry a known cover before generic food."""
    name = venue.name.lower()
    local = {"sukh sagar": "indian", "sri udupi park": "rice", "slv corner": "paneer"}
    if name in local:
        return static(f"food/{local[name]}.webp")
    alternate = VENUES.get(name, "")
    if alternate == primary or "upload.wikimedia.org" in alternate:
        return ""
    return alternate


@register.simple_tag
def photo(obj):
    image = obj.picture or ""
    if re.fullmatch(r"/photos/[a-f0-9-]{36}\.webp", image):
        return image
    if image.startswith("https://") and not image.startswith(
        (
            "https://images.unsplash.com/photo-1600891964599-f61ba0e24092",
            "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe",
        )
    ):
        return image
    if hasattr(obj, "cuisine") and obj.name.lower() in VENUES:
        return VENUES[obj.name.lower()]
    if image.startswith("food/") and not hasattr(obj, "cuisine"):
        # Older demo rows still refer to the original stock image slots.
        replacements = {
            "Crispy chicken burger": "burger",
            "Aloo tikki burger": "burger2",
            "Achari paneer tikka": "paneer",
        }
        if obj.name in replacements:
            return static("food/" + replacements[obj.name] + ".webp")
    if image.startswith("food/") and image.split("/")[-1] in {
        f"{name}.webp"
        for name in [
            *PHOTOS.values(),
            "rice",
            "indian",
            "burger2",
            "pizza2",
            "chicken",
            "paneer",
        ]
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
