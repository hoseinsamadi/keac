from django.contrib import admin

from .models import CompanyDocument, ContactMessage, Product, Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "published")
    list_filter = ("status", "published")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("title", "published")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_filter = ("service",)
    list_display = ("name", "service", "email", "phone", "created_at")
    readonly_fields = ("name", "service", "email", "phone", "message", "created_at")
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False



@admin.register(CompanyDocument)
class CompanyDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "published", "sort_order", "created_at")
    list_filter = ("kind", "published")
    list_editable = ("published", "sort_order")
    search_fields = ("title", "summary")
    ordering = ("sort_order", "-created_at")
