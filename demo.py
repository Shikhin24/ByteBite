"""Run a disposable local demo or build an anonymous Render static preview."""

import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def prepare():
    os.environ.pop("RENDER", None)
    os.environ.update(
        DJANGO_SETTINGS_MODULE="ByteBite.settings",
        DATABASE_URL="",
        DEBUG="True",
        SECRET_KEY=secrets.token_urlsafe(48),
        RAZORPAY_KEY_ID="",
        RAZORPAY_KEY_SECRET="",
    )
    import django
    from django.conf import settings

    settings.DATABASES = {
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
    }
    settings.STATIC_ROOT = ROOT / "public" / "static"
    django.setup()
    from django.core.management import call_command

    call_command("migrate", verbosity=0, interactive=False)
    call_command("seed_data")


def create_preview_accounts():
    """Only available in the in-memory loopback server. Never run during static builds."""
    from django.conf import settings
    from django.contrib.auth.hashers import make_password
    from delivery.models import User

    if settings.DATABASES["default"]["NAME"] != ":memory:":
        raise RuntimeError("Demo roles require an isolated database.")
    settings.PREVIEW_USERS = {
        role: User.objects.create(
            username=role.title(),
            email=f"{role}@demo.invalid",
            password=make_password(None),
            is_manager=role == "admin",
        ).pk
        for role in ("customer", "admin")
    }


def build_preview():
    from django.core.management import call_command
    from django.template.loader import render_to_string
    from delivery.views import catalog

    call_command("collectstatic", verbosity=0, interactive=False)
    html = render_to_string(
        "customer_home.html",
        {
            **catalog(),
            "preview": "https://bytebiteapp.onrender.com",
        },
    )
    (ROOT / "public" / "index.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    prepare()
    if "--static" in sys.argv:
        build_preview()
    else:
        create_preview_accounts()
        # Serve in a single thread so the temporary database lives for the whole session.
        from wsgiref.simple_server import make_server, WSGIServer
        from django.contrib.staticfiles.handlers import StaticFilesHandler
        from django.core.wsgi import get_wsgi_application

        class PreviewServer(WSGIServer):
            # Allow concurrent browser requests for all assets to queue on Windows.
            request_queue_size = 128

        with make_server(
            "127.0.0.1",
            8018,
            StaticFilesHandler(get_wsgi_application()),
            server_class=PreviewServer,
        ) as server:
            print(
                "ByteBite demo at http://127.0.0.1:8018/ (Ctrl+C to stop)", flush=True
            )
            server.serve_forever()
