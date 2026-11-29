from django.contrib import admin

from .models import ContactMessage, Product, Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "published")
    list_filter = ("status", "published")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("title", "published")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "created_at")
    readonly_fields = ("name", "email", "phone", "message", "created_at")
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

