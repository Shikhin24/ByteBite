from django.conf import settings
from django.db.models import F
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Restaurant
from .orders import cart_quantities
from .templatetags.food import category


@require_safe
def ready(request):
    return HttpResponse(status=204)


@require_safe
def discover(request):
    # The CDN preview and production database do not share primary keys.
    match = Restaurant.objects.filter(
        name=request.GET.get("name"), area=request.GET.get("area")
    ).first()
    if not match:
        return redirect("index")
    dish = request.GET.get("dish")
    if dish:
        item = match.items.filter(name=dish).first()
        if item:
            return redirect(reverse("view_menu", args=[match.pk], fragment=f"dish-{item.pk}"))
    return redirect("view_menu", match.pk)


@never_cache
@require_safe
def index(request):
    return render(request, "customer_home.html", catalog())


def catalog():
    # One database round trip, including restaurants with an empty menu.
    rows = Restaurant.objects.annotate(
        dish_id=F("items__id"), dish_name=F("items__name"), dish_price=F("items__price")
    ).order_by("-rating", "id", "items__id")
    restaurants = []
    menus = {}
    for r in rows:
        if r.pk not in menus:
            r.group = category(r)
            restaurants.append(r)
            menus[r.pk] = []
        if r.dish_id is not None:
            menus[r.pk].append((r.dish_id, r.dish_name, r.dish_price))
    groups = {r.group for r in restaurants}
    choices = [
        g
        for g in (
            "Biryani",
            "Pizza",
            "Burgers",
            "South Indian",
            "Chinese",
            "North Indian",
            "Grill",
            "Italian",
            "Healthy",
            "Mexican",
        )
        if g in groups
    ]
    return {
        "restaurants": restaurants,
        "menus": menus,
        "maps_browser_key": settings.MAPS_BROWSER_KEY,
        "choices": choices,
        "areas": sorted({r.area for r in restaurants}),
    }


@never_cache
@require_safe
def view_menu(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, pk=restaurant_id)
    restaurant.group = category(restaurant)
    counts = cart_quantities(request)
    items = list(restaurant.items.select_related("restaurant").order_by("id"))
    for item in items:
        item.qty = counts.get(item.pk, 0)
    return render(
        request,
        "view_menu.html",
        {
            "restaurant": restaurant,
            "maps_browser_key": settings.MAPS_BROWSER_KEY,
            "items": items,
            "cart_count": sum(counts.values()),
        },
    )
