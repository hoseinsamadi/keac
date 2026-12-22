from django.contrib import admin

from django.urls import reverse
from django.utils.html import format_html
from .models import SupportAccount, Customer, Deal, Negotiation, Category, Post, CompanyDocument, ContactMessage, Product, Project


admin.site.site_header = "مدیریت کیوان"
admin.site.site_title = "کیوان ارتباطات عصر کاسپین"
admin.site.index_title = "پیشخوان"


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    search_fields = ("title", "description")
    list_display = ("title", "status", "published")
    list_filter = ("status", "published")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    search_fields = ("title", "description")
    list_filter = ("published",)
    list_display = ("title", "position", "published", "website")
    list_editable = ("position", "published")
    ordering = ("position", "-pk")
    fieldsets = (
        ("معرفی محصول", {"fields": ("title", "tagline", "description", "features", "image")}),
        ("لینک‌ها و انتشار", {"fields": ("slug", "website", "position", "published")}),
    )

    def get_readonly_fields(self, request, obj=None):
        return ("slug",) if obj and obj.slug in ("simorgh", "kazhvan") else ()


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    change_form_template = "admin/consultation.html"
    list_filter = ("stage", "service", "created_at")
    search_fields = ("name", "email", "phone", "message")
    list_editable = ("stage",)
    fields = ("name", "service", "phone", "email", "message", "created_at", "stage", "note")
    list_display = ("name", "service", "stage", "phone", "created_at")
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


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "kind", "publish_at", "featured", "published")
    list_filter = ("kind", "category", "published", "featured", "indexed")
    list_editable = ("featured", "published")
    search_fields = ("title", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        ("محتوا", {"fields": ("title", "kind", "category", "summary", "body")}),
        ("تصویر شاخص", {"fields": ("cover", "alt")}),
        ("سئو و نشانی", {"fields": ("slug", "seo_title", "description", "indexed"),
                        "description": "اگر عنوان و توضیحات سئو خالی باشند، عنوان و چکیده مطلب نمایش داده می‌شوند."}),
        ("انتشار", {"fields": ("publish_at", "featured", "published")}),
    )


class HistoryInline(admin.StackedInline):
    model = Negotiation
    extra = 0
    readonly_fields = ("author",)
    fields = (("channel", "occurred"), "summary", "author")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "contact", "phone", "email", "created")
    search_fields = ("name", "contact", "phone", "email")
    readonly_fields = ("opportunities", "support_tickets", "maintenance")

    @admin.display(description="نگهداری")
    def maintenance(self, obj):
        if obj:
            return format_html('<a href="{}?customer={}">قراردادها، تجهیزات و سطح خدمت</a>', reverse("operations"), obj.pk)

    @admin.display(description="پشتیبانی")
    def support_tickets(self, obj):
        if obj:
            return format_html('<a href="{}?customer={}">تیکت‌های مشتری</a>', reverse("support"), obj.pk)
        return "—"

    @admin.display(description="فرصت‌های فروش")
    def opportunities(self, obj):
        if not obj:
            return "—"
        return format_html('<a href="{}?customer__id__exact={}">مشاهده فرصت‌های مشتری</a>',
                           reverse("admin:keac_deal_changelist"), obj.pk)


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    change_form_template = "admin/deal_form.html"
    list_display = ("title", "customer", "stage", "amount", "owner", "due")
    list_filter = ("stage", "owner", "service", "due")
    search_fields = ("title", "customer__name", "customer__phone", "next_action")
    list_select_related = ("customer", "owner")
    inlines = (HistoryInline,)
    fieldsets = (
        ("مشخصات فرصت", {"fields": ("customer", "title", "service", "owner")}),
        ("فروش و پیگیری", {"fields": ("stage", "amount", "final_amount", "won_on", "next_action", "due")}),
    )

    def get_changeform_initial_data(self, request):
        return {"owner": request.user.pk, **super().get_changeform_initial_data(request)}

    def save_formset(self, request, form, formset, change):
        for child in formset.forms:
            if child.instance._state.adding:
                child.instance.author = request.user
        formset.save()


@admin.register(Negotiation)
class NegotiationAdmin(admin.ModelAdmin):
    list_display = ("deal", "channel", "occurred", "author")
    list_filter = ("channel", "author")
    search_fields = ("summary", "deal__title", "deal__customer__name")
    readonly_fields = ("author",)
    list_select_related = ("deal__customer", "author")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
        super().save_model(request, obj, form, change)




@admin.register(SupportAccount)
class SupportAccountAdmin(admin.ModelAdmin):
    list_display = ("customer", "user")
    search_fields = ("customer__name", "user__username")
    list_select_related = ("customer", "user")


from .models import Contract, Equipment, Maintenance, ServiceLog, Receipt, Invoice, InvoiceItem, Expense


class Items(admin.TabularInline):
    model = InvoiceItem
    extra = 0
    min_num = 1

    def get_formset(self, request, obj=None, **kwargs):
        return super().get_formset(request, obj, validate_min=True, **kwargs)

    def has_add_permission(self, request, obj=None):
        return not (obj and obj.issued) and super().has_add_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        return not (obj and obj.issued) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not (obj and obj.issued) and super().has_delete_permission(request, obj)


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    inlines = [Items]
    list_display = ("number", "customer", "issued", "date", "due", "document")
    search_fields = ("number", "customer__name")
    list_filter = ("issued", "date")
    actions = None

    @admin.display(description="نسخه چاپی")
    def document(self, obj):
        return format_html('<a href="{}">نمایش و چاپ</a>', reverse("finance_document", args=[obj.pk]))

    def has_change_permission(self, request, obj=None):
        return not (obj and obj.issued) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not (obj and obj.issued) and super().has_delete_permission(request, obj)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "amount", "date", "contract")
    search_fields = ("title", "category")
    list_filter = ("category", "date")



@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ("reference", "invoice", "contract", "amount", "state", "cheque", "due", "paid_on")
    list_filter = ("state", "due", "paid_on")
    search_fields = ("contract__number", "invoice__number", "invoice__customer__name", "cheque", "reference")
    autocomplete_fields = ("contract",)


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("number", "title", "customer", "start", "end", "condition", "enabled")
    search_fields = ("number", "title", "customer__name")
    list_filter = ("enabled", "customer", "end")
    list_select_related = ("customer",)

    @admin.display(description="وضعیت")
    def condition(self, obj):
        return obj.status


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "customer", "model", "serial", "location", "contract")
    search_fields = ("name", "code", "serial", "location", "customer__name")
    list_filter = ("customer",)
    list_select_related = ("customer", "contract")


@admin.register(Maintenance)
class MaintenanceAdmin(admin.ModelAdmin):
    list_display = ("task", "equipment", "agent", "due", "interval", "enabled", "complete")
    list_filter = ("enabled", "equipment__customer", "agent", "due")
    search_fields = ("task", "equipment__code", "equipment__customer__name")
    list_select_related = ("equipment", "agent")

    def get_readonly_fields(self, request, obj=None):
        return ("equipment", "task") if obj and obj.servicelog_set.exists() else ()

    @admin.display(description="عملیات")
    def complete(self, obj):
        if obj.enabled:
            return format_html('<a href="{}">ثبت انجام سرویس</a>', reverse("complete_service", args=[obj.pk]))


@admin.register(ServiceLog)
class ServiceLogAdmin(admin.ModelAdmin):
    list_display = ("plan", "scheduled", "completed", "author")
    search_fields = ("plan__equipment__code", "report", "plan__equipment__customer__name")
    list_select_related = ("plan__equipment", "author")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
