"""The demo menu is illustrative. Prices and offerings are not vendor data."""

from urllib.parse import urlencode

from django.core.management.base import BaseCommand
from django.db import transaction

from delivery.models import Item, Restaurant

# Name, area, cuisine, rating, cover, dish codes in display order.
# The original catalog position is immaterial to the upgrade command.
CATALOG = [
    (
        "Domino's Pizza",
        "Indiranagar",
        "Pizza",
        4.1,
        "pizza",
        "margherita chickenpizza paneerpizza corn",
    ),
    (
        "Pizza Hut",
        "Whitefield",
        "Pizza",
        4.0,
        "pizza2",
        "chickenpizza olive margherita arrabbiata",
    ),
    (
        "La Pino'z Pizza",
        "BTM",
        "Pizza",
        4.2,
        "pizza",
        "paneerpizza corn olive chickenpizza",
    ),
    (
        "Onesta",
        "JP Nagar",
        "Italian",
        4.3,
        "pasta",
        "pesto margherita arrabbiata olive",
    ),
    (
        "Little Italy",
        "Indiranagar",
        "Italian (Veg)",
        4.4,
        "pizza2",
        "olive pesto salad margherita",
    ),
    ("Truffles", "Koramangala", "American", 4.5, "burger", "cheese crunch bean wings"),
    (
        "Burger King",
        "MG Road",
        "Burgers",
        4.0,
        "burger2",
        "crunch tikki cheese paneerburger",
    ),
    (
        "McDonald's",
        "Brigade Road",
        "Fast Food",
        3.9,
        "burger",
        "tikki crunch paneerburger strips",
    ),
    ("Leon Grill", "HSR Layout", "Fast Food", 4.3, "grill", "peri bean cheese wings"),
    (
        "California Burrito",
        "Indiranagar",
        "Mexican",
        4.4,
        "taco",
        "taco burrito salsa chipotle",
    ),
    ("KFC", "Jayanagar", "Fried Chicken", 4.0, "chicken", "strips wings crunch peri"),
    (
        "Empire Restaurant",
        "Church Street",
        "North Indian",
        4.2,
        "indian",
        "butter tikka biryani dal",
    ),
    (
        "Meghana Foods",
        "Residency Road",
        "Andhra",
        4.6,
        "biryani",
        "boneless chilli pulao paneerbiryani",
    ),
    (
        "Nandhana Palace",
        "Marathahalli",
        "Andhra",
        4.3,
        "curry",
        "chilli gongura biryani pulao",
    ),
    (
        "Chicken County",
        "Rajajinagar",
        "Grill & BBQ",
        4.1,
        "grill",
        "kebab peri wings biryani",
    ),
    (
        "Vidyarthi Bhavan",
        "Basavanagudi",
        "South Indian",
        4.6,
        "dosa",
        "masala plain rice podi",
    ),
    ("CTR", "Malleshwaram", "South Indian", 4.5, "dosa", "benne masala plain onion"),
    ("MTR", "Lalbagh", "South Indian", 4.4, "dosa", "rava rice masala benne"),
    (
        "Nagarjuna",
        "Residency Road",
        "South Indian",
        4.3,
        "biryani",
        "pulao rice lemon curd",
    ),
    (
        "Taaza Thindi",
        "Jayanagar",
        "South Indian",
        4.5,
        "dosa",
        "plain masala podi lemon",
    ),
    (
        "Sukh Sagar",
        "Gandhi Bazaar",
        "Pure Veg",
        4.1,
        "indian",
        "paneer plain onion dal",
    ),
    ("Adiga's", "Majestic", "Pure Veg", 4.0, "dosa", "onion rice curd rava"),
    ("SLV", "Yelahanka", "Pure Veg", 4.2, "rice", "lemon plain rava masala"),
    ("Udupi Upahar", "Indiranagar", "Pure Veg", 4.3, "dosa", "podi curd onion benne"),
    ("Veena Stores", "Malleshwaram", "Pure Veg", 4.6, "rice", "rice lemon curd podi"),
    (
        "Mainland China",
        "Whitefield",
        "Chinese",
        4.2,
        "noodles",
        "hakka fried garlic egg",
    ),
    (
        "Beijing Bites",
        "Electronic City",
        "Chinese",
        4.0,
        "rice",
        "fried chickenrice hakka sesame",
    ),
    (
        "Chung Wah",
        "Richmond Road",
        "Chinese",
        4.1,
        "noodles",
        "garlic egg sesame fried",
    ),
    (
        "Mamagoto",
        "Forum Mall",
        "Pan Asian",
        4.4,
        "noodles",
        "sesame chickenrice salad garlic",
    ),
    ("Wow! China", "BTM", "Chinese", 4.0, "rice", "chickenrice sesame hakka fried"),
    (
        "Barbeque Nation",
        "Indiranagar",
        "BBQ",
        4.3,
        "grill",
        "tikka kebab wings paneertikka",
    ),
    (
        "Absolute Barbeques",
        "Marathahalli",
        "BBQ",
        4.4,
        "grill",
        "paneertikka peri kebab pulao",
    ),
    (
        "Smoke House Deli",
        "UB City",
        "Continental",
        4.2,
        "pasta",
        "arrabbiata salad pesto cheese",
    ),
    (
        "The Black Pearl",
        "Whitefield",
        "BBQ",
        4.3,
        "grill",
        "wings paneertikka tikka biryani",
    ),
    (
        "Punjabi Rasoi",
        "Yelahanka",
        "North Indian",
        4.1,
        "curry",
        "dal paneer butter tikka",
    ),
    ("EatFit", "HSR Layout", "Healthy", 4.1, "healthy", "salad salsa quinoa sprouts"),
    (
        "FreshMenu",
        "Koramangala",
        "Multi-Cuisine",
        4.0,
        "healthy",
        "quinoa pesto butter sesame",
    ),
    (
        "Biryani Zone",
        "Bellandur",
        "Biryani",
        4.2,
        "biryani",
        "biryani boneless paneerbiryani kebab",
    ),
    (
        "Paradise Biryani",
        "Electronic City",
        "Biryani",
        4.1,
        "biryani",
        "mutton biryani pulao tikka",
    ),
    (
        "Hyderabadi Biryani House",
        "BTM",
        "Biryani",
        4.3,
        "biryani",
        "paneerbiryani mutton boneless chilli",
    ),
]


def dish(name, description, price, image, *, meat=False):
    return dict(
        name=name,
        description=description,
        price=price,
        nonVeg=meat,
        picture=f"food/{image}.webp",
    )


DISHES = {
    "margherita": dish(
        "Classic Margherita",
        "Basil, mozzarella and crushed tomatoes on a thin crust.",
        229,
        "pizza",
    ),
    "chickenpizza": dish(
        "Smoky chicken pizza",
        "Charred chicken, red onion and smoked paprika.",
        379,
        "pizza2",
        meat=True,
    ),
    "paneerpizza": dish(
        "Tandoori paneer pizza",
        "Spiced paneer, green peppers and mozzarella.",
        329,
        "pizza2",
    ),
    "olive": dish(
        "Olive & mushroom pizza",
        "Roasted mushrooms, black olives and garlic oil.",
        349,
        "pizza2",
    ),
    "corn": dish(
        "Golden corn pizza",
        "Sweet corn and bubbling cheese on a crisp base.",
        249,
        "pizza",
    ),
    "arrabbiata": dish(
        "Penne arrabbiata",
        "Penne tossed in a fiery tomato and garlic sauce.",
        295,
        "pasta",
    ),
    "pesto": dish(
        "Basil pesto pasta",
        "Fresh basil, garlic, toasted cashews and olive oil.",
        355,
        "pasta",
    ),
    "cheese": dish(
        "Grilled chicken melt",
        "Grilled chicken, cheddar and caramelised onions.",
        275,
        "burger",
        meat=True,
    ),
    "crunch": dish(
        "Crispy chicken burger",
        "Fried chicken, pickles and pepper mayo in a toasted bun.",
        229,
        "burger",
        meat=True,
    ),
    "bean": dish(
        "Black bean burger",
        "Cumin-spiced bean patty with tomato relish.",
        205,
        "burger2",
    ),
    "tikki": dish(
        "Aloo tikki burger",
        "Crisp potato patty, sliced onions and mint chutney.",
        119,
        "burger2",
    ),
    "paneerburger": dish(
        "Chilli paneer burger",
        "Crumbed paneer, slaw and smoky chilli sauce.",
        199,
        "burger2",
    ),
    "wings": dish(
        "Hot honey wings",
        "Six chicken wings glazed with honey and crushed chillies.",
        269,
        "chicken",
        meat=True,
    ),
    "strips": dish(
        "Buttermilk chicken strips",
        "Five pepper-crusted chicken tenders with garlic dip.",
        239,
        "chicken",
        meat=True,
    ),
    "peri": dish(
        "Peri peri chicken",
        "Flame-grilled chicken with lime and bird’s eye chillies.",
        299,
        "grill",
        meat=True,
    ),
    "taco": dish(
        "Bean & corn tacos",
        "Two soft tacos with beans, corn and fresh salsa.",
        189,
        "taco",
    ),
    "burrito": dish(
        "Grilled chicken burrito",
        "Coriander rice, chicken, beans and sour cream in a tortilla.",
        289,
        "taco",
        meat=True,
    ),
    "salsa": dish(
        "Roasted corn salad",
        "Charred corn, cucumber, tomato salsa and lime.",
        185,
        "healthy",
    ),
    "chipotle": dish(
        "Chipotle rice bowl",
        "Brown rice, pinto beans, peppers and smoky chipotle sauce.",
        259,
        "rice",
    ),
    "butter": dish(
        "Butter chicken",
        "Tandoori chicken simmered in a rich tomato and fenugreek gravy.",
        345,
        "indian",
        meat=True,
    ),
    "tikka": dish(
        "Chicken tikka",
        "Yoghurt-marinated chicken roasted over charcoal.",
        299,
        "grill",
        meat=True,
    ),
    "dal": dish(
        "Dal makhani", "Black lentils slow-cooked with butter and cream.", 229, "curry"
    ),
    "paneer": dish(
        "Paneer butter masala",
        "Soft paneer in tomato, cashew and butter gravy.",
        269,
        "indian",
    ),
    "chilli": dish(
        "Andhra chilli chicken",
        "Bone-in chicken cooked with fresh green chilli and curry leaves.",
        315,
        "chicken",
        meat=True,
    ),
    "gongura": dish(
        "Gongura chicken curry",
        "Tangy sorrel leaves, red chilli and tender chicken.",
        339,
        "curry",
        meat=True,
    ),
    "kebab": dish(
        "Chicken seekh kebab",
        "Minced chicken skewers with coriander and mint chutney.",
        289,
        "grill",
        meat=True,
    ),
    "paneertikka": dish(
        "Achari paneer tikka",
        "Paneer and bell pepper skewers with pickle spices.",
        249,
        "paneer",
    ),
    "masala": dish(
        "Masala dosa",
        "Golden dosa folded over turmeric potato masala with coconut chutney.",
        105,
        "dosa",
    ),
    "plain": dish(
        "Plain dosa", "Thin, crisp dosa with sambar and two chutneys.", 79, "dosa"
    ),
    "benne": dish(
        "Benne masala dosa",
        "Butter-roasted dosa with a soft centre and spiced potatoes.",
        125,
        "dosa",
    ),
    "rava": dish(
        "Rava dosa", "Lacy semolina dosa seasoned with cumin and pepper.", 119, "dosa"
    ),
    "onion": dish(
        "Onion uttapam",
        "Thick rice pancake topped with onions and green chilli.",
        99,
        "dosa",
    ),
    "podi": dish(
        "Ghee podi dosa",
        "House lentil spice mix and ghee on a crisp dosa.",
        115,
        "dosa",
    ),
    "rice": dish(
        "Bisi bele bath",
        "Rice and lentils cooked with vegetables, tamarind and warming spices.",
        129,
        "rice",
    ),
    "curd": dish(
        "Curd rice", "Cool yoghurt rice with mustard seeds and ginger.", 95, "rice"
    ),
    "lemon": dish(
        "Chitranna", "Lemon rice tempered with peanuts and curry leaves.", 85, "rice"
    ),
    "hakka": dish(
        "Veg Hakka noodles",
        "Wok-tossed noodles with cabbage, carrots and spring onion.",
        219,
        "noodles",
    ),
    "fried": dish(
        "Burnt garlic fried rice",
        "Vegetable fried rice finished with crisp garlic flakes.",
        199,
        "rice",
    ),
    "garlic": dish(
        "Chilli garlic chicken noodles",
        "Chicken strips, chilli oil and garlic tossed over high heat.",
        279,
        "noodles",
        meat=True,
    ),
    "egg": dish(
        "Egg fried rice",
        "Scrambled eggs, soy and spring onions.",
        225,
        "rice",
        meat=True,
    ),
    "chickenrice": dish(
        "Schezwan chicken rice",
        "Chicken fried rice with red chilli paste and peppers.",
        249,
        "rice",
        meat=True,
    ),
    "sesame": dish(
        "Sesame noodles", "Toasted sesame, ginger and crisp vegetables.", 245, "noodles"
    ),
    "salad": dish(
        "Garden salad",
        "Mixed leaves, tomatoes and cucumber in lemon dressing.",
        175,
        "healthy",
    ),
    "quinoa": dish(
        "Quinoa & chickpea bowl",
        "Herbed quinoa, spiced chickpeas and seasonal greens.",
        249,
        "healthy",
    ),
    "sprouts": dish(
        "Moong sprout chaat",
        "Steamed sprouts, onion, coriander and tamarind.",
        155,
        "healthy",
    ),
    "biryani": dish(
        "Chicken dum biryani",
        "Basmati and bone-in chicken slow-cooked with mint and saffron.",
        319,
        "biryani",
        meat=True,
    ),
    "boneless": dish(
        "Boneless chicken biryani",
        "Spiced chicken bites layered with fragrant rice and fried onions.",
        359,
        "biryani",
        meat=True,
    ),
    "paneerbiryani": dish(
        "Paneer biryani",
        "Seared paneer, aromatic rice and cooling cucumber raita.",
        279,
        "biryani",
    ),
    "mutton": dish(
        "Hyderabadi mutton biryani",
        "Tender mutton and basmati sealed with whole spices and saffron.",
        425,
        "biryani",
        meat=True,
    ),
    "pulao": dish(
        "Vegetable pulao",
        "Seasonal vegetables and basmati with cloves and bay leaves.",
        199,
        "rice",
    ),
}


class Command(BaseCommand):
    help = "Add demo restaurants with curated menus, skipping existing listings."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report missing listings without writing.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        added = dishes = 0
        for name, area, cuisine, rating, cover, codes in CATALOG:
            if Restaurant.objects.filter(name__iexact=name, area__iexact=area).exists():
                continue
            added += 1
            dishes += len(codes.split())
            if options["dry_run"]:
                continue
            location = urlencode({"api": 1, "query": f"{name}, {area}, Bengaluru"})
            restaurant = Restaurant.objects.create(
                name=name,
                area=area,
                cuisine=cuisine,
                rating=rating,
                picture=f"food/{cover}.webp",
                location_url=f"https://www.google.com/maps/search/?{location}",
            )
            Item.objects.bulk_create(
                [Item(restaurant=restaurant, **DISHES[code]) for code in codes.split()]
            )
        action = "Would add" if options["dry_run"] else "Added"
        self.stdout.write(
            f"{action} {added} restaurants and {dishes} dishes. Skipped {len(CATALOG) - added}."
        )
