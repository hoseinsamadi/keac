from django import template
from django.db.models import Count, Q
from django.urls import reverse

from django.utils import timezone
from keac.models import Post, CompanyDocument, ContactMessage, Product, Project

register = template.Library()


@register.filter
def digits(value):
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


@register.simple_tag(takes_context=True)
def overview(context):
    result = {"cards": []}
    user = context["request"].user
    sections = [
        (ContactMessage, "درخواست‌های مشاوره", "جدید", Q(stage="new"), "M3 4h18v13H9l-6 4z M7 9h10M7 12h6"),
        (Post, "مقالات و اخبار", "منتشرشده", Q(published=True, publish_at__lte=timezone.now()), "M3 4h18v16H3z M7 8h10M7 12h10M7 16h5"),
        (Project, "پروژه‌ها", "در حال اجرا", Q(status="active"), "M2 7h20v13H2z M8 7V4h8v3M2 12h20"),
        (Product, "محصولات", "منتشرشده", Q(published=True), "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5M12 12v10"),
        (CompanyDocument, "مجوزها و رزومه", "منتشرشده", Q(published=True), "M5 2h9l5 5v15H5z M14 2v6h5M9 12h6M9 16h6"),
    ]
    for model, title, label, condition, icon in sections:
        name = model._meta.model_name
        if not (user.has_perm("keac.view_" + name) or user.has_perm("keac.change_" + name)):
            continue
        url = reverse(f"admin:keac_{name}_changelist")
        stats = model.objects.aggregate(total=Count("pk"), subset=Count("pk", filter=condition))
        result["cards"].append(dict(stats, title=title, label=label, icon=icon, url=url))
        if model is ContactMessage:
            result["inbox"] = url
            result["latest"] = model.objects.order_by("-created_at")[:6]
    return result


@register.filter
def money(value):
    return digits(f"{value:,}")


@register.filter
def fin_date(value):
    import jdatetime
    return digits(jdatetime.date.fromgregorian(date=value).strftime("%Y/%m/%d")) if value else "—"
