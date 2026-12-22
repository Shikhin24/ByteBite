"""Catalog photo inputs and cacheable, normalized uploads."""

import re
from io import BytesIO
from urllib.parse import unquote, urlsplit

from django import forms
from django.core.validators import URLValidator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_safe
from PIL import Image, ImageOps

from .models import CatalogPhoto, Restaurant


def photo_address(url):
    """Extract only explicit Google-hosted photo URLs. Never fetch a listing."""
    parts = urlsplit(url)
    if parts.hostname not in {
        "maps.app.goo.gl",
        "goo.gl",
        "google.com",
        "www.google.com",
        "maps.google.com",
    }:
        return url
    for embedded in re.findall(r"!6s([^!]+)", parts.path):
        match = re.fullmatch(
            r"(https://lh[1-6]\.googleusercontent\.com/(?:gps-cs-s|p|gps-proxy)/[\w-]+)"
            r"(?:=[a-zA-Z0-9_-]+)?",
            unquote(embedded),
            re.ASCII,
        )
        if match:
            return match[1] + "=w960-h720-k-no"
    raise forms.ValidationError(
        "Open a photo in Google Maps and copy its full browser URL, or upload an image."
    )


def encode_photo(file):
    if file.size > 5 * 1024 * 1024:
        raise forms.ValidationError("Choose a photo under 5 MB.")
    try:
        with Image.open(file, formats=["JPEG", "PNG", "WEBP"]) as source:
            if source.width * source.height > 16000000 or getattr(
                source, "is_animated", False
            ):
                raise forms.ValidationError("Choose a still image under 16 megapixels.")
            source.thumbnail((1000, 800), Image.Resampling.LANCZOS)
            image = ImageOps.exif_transpose(source).convert("RGBA")
            image.info.clear()
            buf = BytesIO()
            image.save(buf, "WEBP", quality=80)
            return buf.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise forms.ValidationError("Use a readable JPEG, PNG or WebP photo.") from exc


class PhotoForm(forms.ModelForm):
    photo_source = forms.ChoiceField(
        required=False,
        choices=[("keep", "Keep current"), ("upload", "Upload"), ("url", "Image link")],
    )
    picture = forms.URLField(
        label="Image or Google Maps photo URL",
        required=False,
        max_length=2048,
        validators=[URLValidator(schemes=["https"])],
        widget=forms.URLInput(
            attrs={"placeholder": "https://…", "autocomplete": "off"}
        ),
    )
    photo_file = forms.FileField(
        label="Photo",
        required=False,
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current = self.instance.picture
        self.initial["picture"] = current if current.startswith("https://") else ""
        self.initial["photo_source"] = "keep" if current else "upload"
        self.original_photo = current

    def clean(self):
        data = super().clean()
        mode = data.get("photo_source")
        if not mode:
            mode = (
                "keep"
                if self.original_photo.startswith(("food/", "/photos/"))
                else "url"
            )
        data["photo_source"] = mode
        if mode == "upload":
            file = data.get("photo_file")
            if not file:
                self.add_error("photo_file", "Choose a photo to upload.")
            else:
                try:
                    self.photo_content = encode_photo(file)
                except forms.ValidationError as error:
                    self.add_error("photo_file", error)
        elif mode == "url":
            url = data.get("picture")
            if not url:
                if "picture" not in self.errors:
                    self.add_error("picture", "Paste an HTTPS image link.")
            else:
                try:
                    data["picture"] = photo_address(url)
                except forms.ValidationError as error:
                    self.add_error("picture", error)
        elif not self.original_photo:
            self.add_error("photo_source", "Upload a photo or paste its image link.")
        return data

    def save(self, commit=True):
        instance = super().save(commit=False)
        mode = self.cleaned_data["photo_source"]
        if mode == "keep":
            instance.picture = self.original_photo
        elif mode == "url":
            instance.picture = self.cleaned_data["picture"]
        else:
            upload = CatalogPhoto(content=self.photo_content)
            instance.picture = reverse("catalog_photo", args=[upload.pk])
        if not commit:
            raise ValueError("Photo changes require an atomic save.")
        instance.save()
        if mode != "keep":
            owner = {
                "restaurant" if isinstance(instance, Restaurant) else "item": instance
            }
            if self.original_photo.startswith("/photos/"):
                CatalogPhoto.objects.filter(**owner).delete()
            if mode == "upload":
                for key, value in owner.items():
                    setattr(upload, key, value)
                upload.save()
        return instance


@require_safe
def serve(request, photo_id):
    photo = get_object_or_404(CatalogPhoto, pk=photo_id)
    response = HttpResponse(bytes(photo.content), content_type="image/webp")
    response["Cache-Control"] = "public, max-age=86400, immutable"
    return response
