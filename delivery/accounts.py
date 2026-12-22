from functools import wraps

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.hashers import check_password, make_password
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.middleware.csrf import rotate_token
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .models import User


def current_customer(request):
    if not hasattr(request, "_customer"):
        pk = request.session.get("customer_id")
        request._customer = (
            User.objects.filter(pk=pk)
            .defer("password")
            .annotate(basket_size=Sum("cart__cart_items__quantity", default=0))
            .first()
            if pk
            else None
        )
        if pk and not request._customer:
            request.session.flush()
    return request._customer


def manager_required(view):
    @wraps(view)
    @never_cache
    def protected(request, *args, **kwargs):
        user = current_customer(request)
        if not user or not user.is_manager:
            return redirect("index")
        return view(request, *args, **kwargs)

    return protected


def navigation(request):
    customer = current_customer(request)
    return {
        "account": customer,
        "cart_count": customer.basket_size
        if customer
        else sum(request.session.get("guest_cart", {}).values()),
    }


class Credentials(forms.Form):
    email = forms.EmailField(
        max_length=128, widget=forms.EmailInput(attrs={"autocomplete": "email"})
    )
    password = forms.CharField(
        strip=False,
        max_length=128,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class Registration(Credentials):
    username = forms.CharField(
        label="Your name",
        max_length=20,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    password = forms.CharField(
        strip=False,
        min_length=8,
        max_length=128,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    field_order = ("username", "email", "password")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This email is already registered. Try signing in."
            )
        return email


class Profile(forms.ModelForm):
    mobile = forms.RegexField(
        r"^[0-9]{10}$",
        required=False,
        label="Mobile number",
        widget=forms.TextInput(
            attrs={"inputmode": "tel", "autocomplete": "tel-national"}
        ),
    )
    address = forms.CharField(
        required=False,
        max_length=500,
        label="Delivery address",
        widget=forms.Textarea(attrs={"rows": 3, "autocomplete": "street-address"}),
    )

    class Meta:
        model = User
        fields = ("username", "mobile", "address")
        labels = {"username": "Your name"}


@never_cache
@require_http_methods(["GET", "POST"])
def login_page(request, register=False):

    after = request.POST.get("next") or request.GET.get("next", "")
    if not after.startswith("/") or not url_has_allowed_host_and_scheme(
        after, allowed_hosts=set()
    ):
        after = ""
    form = (Registration if register else Credentials)(
        request.POST if request.method == "POST" else None
    )
    preview = getattr(settings, "PREVIEW_USERS", {})
    demo_id = preview.get(request.POST.get("demo")) if not register else None
    if demo_id:
        user = User.objects.get(pk=demo_id)
        return start_session(request, user, "" if user.is_manager else after)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        email = data["email"]
        if register:
            try:
                with transaction.atomic():
                    user = User.objects.create(
                        email=email,
                        username=data["username"],
                        password=make_password(data["password"]),
                    )
            except IntegrityError:
                form.add_error("email", "This email is already registered.")
                user = None
        else:
            # A legacy database can have addresses differing only by case.
            # Accept a unique match, otherwise require the exact spelling.
            matches = list(User.objects.filter(email__iexact=email)[:2])
            if len(matches) == 1:
                user = matches[0]
            elif matches:
                user = User.objects.filter(email=email).first()
            else:
                user = None
            if not user or not check_password(data["password"], user.password):
                user = None
                form.add_error(None, "Check your email and password and try again.")
        if user:
            return start_session(request, user, after)
    return render(
        request,
        "account.html",
        {
            "form": form,
            "register": register,
            "after": after,
            "demo_roles": bool(preview),
        },
    )


def start_session(request, user, after):
    from .orders import merge_guest

    # A fresh visitor has no session to rotate. Middleware creates the new
    # session once, with the customer ID already in it.
    if request.session.session_key:
        request.session.cycle_key()
    rotate_token(request)
    request.session.pop("is_admin", None)
    request.session.pop("username", None)
    request.session["customer_id"] = user.pk
    if request.session.get("guest_cart") and not merge_guest(request, user):
        messages.warning(
            request,
            "Your saved cart is from a different restaurant. We kept it unchanged.",
        )
    return redirect(after or ("admin_home" if user.is_manager else "customer_home"))


@require_POST
def logout_view(request):
    request.session.flush()
    return redirect("index")


@never_cache
@require_http_methods(["GET", "POST"])
def profile(request):
    user = current_customer(request)
    if not user:
        return redirect("signin")
    form = Profile(request.POST if request.method == "POST" else None, instance=user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been saved.")
        return redirect("profile")
    return render(request, "account.html", {"form": form, "editing": True})
