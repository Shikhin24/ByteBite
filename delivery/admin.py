from django.contrib import admin

from .models import Cart, Item, Restaurant, User


@admin.register(User)
class CustomerAdmin(admin.ModelAdmin):
    # Customer credentials are managed by the account flow. Manager privileges
    # can only be assigned through the trusted grant_manager command.
    fields = ("username", "email", "mobile", "address", "is_manager")
    readonly_fields = fields
    list_display = ("username", "email", "is_manager")
    search_fields = ("username", "email")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(Restaurant)
admin.site.register(Item)
admin.site.register(Cart)
