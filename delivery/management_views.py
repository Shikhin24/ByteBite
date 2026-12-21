"""Catalog management. Access requires a manager account on every request."""

from decimal import Decimal

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import (
    require_POST,
    require_safe,
    require_http_methods,
)

from .accounts import manager_required
from .models import AdminActivity, Item, Order, Restaurant

web_url = URLValidator(schemes=["https", "http"])


class PhotoForm(forms.ModelForm):
    picture = forms.URLField(
        label="Photo URL", max_length=500, validators=[URLValidator(schemes=["https"])]
    )
    # Bundled catalog images use static paths, not remotely hosted URLs.
    # Keep those untouched unless the manager supplies a replacement.
    replacement = forms.URLField(
        label="Replace bundled photo (optional)",
        required=False,
        max_length=500,
        validators=[URLValidator(schemes=["https"])],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.picture.startswith("food/"):
            del self.fields["picture"]
        else:
            del self.fields["replacement"]

    def save(self, commit=True):
        if self.cleaned_data.get("replacement"):
            self.instance.picture = self.cleaned_data["replacement"]
        return super().save(commit=commit)


class RestaurantForm(PhotoForm):
    location_url = forms.URLField(
        label="Map link (optional)",
        help_text="For branch photos, use a Google Maps search URL with the verified query_place_id for this location.",
        required=False,
        max_length=500,
        validators=[web_url],
    )
    rating = forms.FloatField(
        min_value=0,
        max_value=5,
        widget=forms.NumberInput(attrs={"step": "any"}),
        label="Rating out of 5",
    )

    class Meta:
        model = Restaurant
        fields = ["name", "area", "cuisine", "rating", "picture", "location_url"]
        labels = {"area": "Neighbourhood", "cuisine": "Cuisines"}
        help_texts = {"cuisine": "Separate multiple cuisines with commas."}

    def clean(self):
        data = super().clean()
        if data.get("name") and data.get("area"):
            matches = Restaurant.objects.filter(
                name__iexact=data["name"], area__iexact=data["area"]
            )
            if matches.exclude(pk=self.instance.pk).exists():
                self.add_error(
                    "name", "This restaurant is already listed in this neighbourhood."
                )
        return data


class DishForm(PhotoForm):
    price = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01"), label="Price (₹)"
    )

    class Meta:
        model = Item
        fields = ["name", "price", "description", "picture", "nonVeg"]
        labels = {"name": "Dish name", "nonVeg": "Contains meat, fish or eggs"}
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def clean_name(self):
        name = self.cleaned_data["name"]
        matches = self.instance.restaurant.items.filter(name__iexact=name)
        if matches.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This dish is already on the menu.")
        return name


@manager_required
@require_safe
def admin_home(request):
    counts = Restaurant.objects.aggregate(
        restaurant_count=Count("pk", distinct=True),
        menu_count=Count("items"),
        empty_count=Count("pk", filter=Q(items__isnull=True)),
    )
    return render(
        request,
        "admin_home.html",
        {
            **counts,
            "recent_orders": Order.objects.exclude(status=Order.Status.PENDING).only(
                "restaurant_name", "total", "status"
            )[:5],
            "activities": AdminActivity.objects.order_by("-created_at", "-pk")[:8],
            "empty_menus": Restaurant.objects.filter(items__isnull=True).order_by(
                "name"
            )[:5],
        },
    )


@manager_required
@require_safe
def show_restaurant(request):
    query = request.GET.get("q", "").strip()[:100]
    scope = request.GET.get("scope", "")
    rows = Restaurant.objects.annotate(dishes=Count("items")).order_by(
        "name", "area", "pk"
    )
    if query:
        rows = rows.filter(
            Q(name__icontains=query)
            | Q(cuisine__icontains=query)
            | Q(area__icontains=query)
        )
    rating = request.GET.get("rating", "")
    if rating in ("3", "4", "4.5"):
        rows = rows.filter(rating__gte=float(rating))
    if scope == "empty":
        rows = rows.filter(dishes=0)
    return render(
        request,
        "show_restaurants.html",
        {
            "page": Paginator(rows, 15).get_page(request.GET.get("page")),
            "q": query,
            "scope": scope,
            "rating": rating,
        },
    )


@manager_required
@require_safe
def open_update_menu(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, pk=restaurant_id)
    query = request.GET.get("q", "").strip()[:100]
    scope = request.GET.get("scope", "")
    rows = restaurant.items.order_by("name", "pk")
    if query:
        rows = rows.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if scope in ("veg", "nonveg"):
        rows = rows.filter(nonVeg=scope == "nonveg")
    return render(
        request,
        "update_menu.html",
        {
            "restaurant": restaurant,
            "q": query,
            "scope": scope,
            "page": Paginator(rows, 15).get_page(request.GET.get("page")),
        },
    )


def _editor(request, form, target, label, restaurant=None):
    verb = "Edit" if form.instance.pk else "Add"
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            saved = form.save()
            action = "Updated" if verb == "Edit" else "Added"
            log = f"{action} {label} · {saved.name}"
            if restaurant:
                log += f" at {restaurant.name}"
            AdminActivity.objects.create(action=log)
        messages.success(request, f"{saved.name} saved.")
        return redirect(target)
    return render(
        request,
        "manager_form.html",
        {
            "form": form,
            "target": target,
            "restaurant": restaurant,
            "title": f"{verb} {label}",
        },
    )


@manager_required
@require_http_methods(["GET", "POST"])
def restaurant_editor(request, restaurant_id=None):
    instance = (
        get_object_or_404(Restaurant, pk=restaurant_id)
        if restaurant_id is not None
        else None
    )
    form = RestaurantForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    return _editor(request, form, reverse("show_restaurant"), "restaurant")


@manager_required
@require_http_methods(["GET", "POST"])
def menu_editor(request, restaurant_id=None, item_id=None):
    if item_id is not None:
        instance = get_object_or_404(
            Item.objects.select_related("restaurant"), pk=item_id
        )
    else:
        instance = Item(restaurant=get_object_or_404(Restaurant, pk=restaurant_id))
    form = DishForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    target = reverse("open_update_menu", args=[instance.restaurant_id])
    return _editor(request, form, target, "dish", instance.restaurant)


@manager_required
@require_POST
@transaction.atomic
def delete_restaurant(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, pk=restaurant_id)
    AdminActivity.objects.create(
        action=f"Removed restaurant · {restaurant.name} in {restaurant.area}"
    )
    restaurant.delete()
    messages.success(request, f"{restaurant.name} and its menu removed.")
    return redirect("show_restaurant")


@manager_required
@require_POST
@transaction.atomic
def delete_menu_item(request, item_id):
    dish = get_object_or_404(Item.objects.select_related("restaurant"), pk=item_id)
    AdminActivity.objects.create(
        action=f"Removed dish · {dish.name} at {dish.restaurant.name}"
    )
    dish.delete()
    messages.success(request, f"{dish.name} removed.")
    return redirect("open_update_menu", restaurant_id=dish.restaurant_id)
