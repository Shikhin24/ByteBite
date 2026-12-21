from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Restaurant
from .orders import cart_count, cart_quantities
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
    return redirect("view_menu", match.pk) if match else redirect("index")


@never_cache
@require_safe
def index(request):
    return render(
        request, "customer_home.html", {**catalog(), "cart_count": cart_count(request)}
    )


def catalog():
    restaurants = list(Restaurant.objects.order_by("-rating", "id"))
    for r in restaurants:
        r.group = category(r)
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
