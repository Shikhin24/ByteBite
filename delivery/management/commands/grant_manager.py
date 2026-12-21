from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from delivery.models import User


class Command(BaseCommand):
    help = "Grant custom dashboard access to one existing customer by exact email, or revoke it."

    def add_arguments(self, parser):
        parser.add_argument(
            "email", help="Existing customer email, including its exact capitalization"
        )
        parser.add_argument(
            "--revoke", action="store_true", help="Remove dashboard access"
        )

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            user = User.objects.select_for_update().get(email=options["email"])
        except User.DoesNotExist:
            raise CommandError(
                "No customer matches that exact email. No changes made."
            ) from None
        user.is_manager = not options["revoke"]
        user.save(update_fields=["is_manager"])
        outcome = "granted" if user.is_manager else "revoked"
        self.stdout.write(
            self.style.SUCCESS(f"Dashboard access {outcome} for customer #{user.pk}.")
        )
