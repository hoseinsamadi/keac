from datetime import timedelta
from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import ContactMessage, Customer, Deal


def allowed(user, name):
    return user.has_perm("keac.view_" + name) or user.has_perm("keac.change_" + name)


def dashboard(request):
    if not all(allowed(request.user, key) for key in ("customer", "deal")):
        raise PermissionDenied
    now = timezone.now()
    tomorrow = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    deals = Deal.objects.select_related("customer", "owner")
    mine = request.GET.get("mine") == "1"
    if mine:
        deals = deals.filter(owner=request.user)
    active = deals.exclude(stage__in=[Deal.Stage.WON, Deal.Stage.LOST])
    columns = []
    for key, title in Deal.Stage.choices:
        rows = deals.filter(stage=key)
        columns.append({"key": key, "title": title, "count": rows.count(), "items": rows[:5]})
    context = {
        **admin.site.each_context(request), "title": "مدیریت ارتباط با مشتریان",
        "mine": mine, "columns": columns, "customers": Customer.objects.count(),
        "active": active.count(), "value": f"{active.aggregate(total=Sum('amount'))['total'] or 0:,}",
        "overdue": active.filter(due__lt=now).count(), "now": now, "tomorrow": tomorrow,
        "agenda": active.filter(due__isnull=False).order_by("due")[:10],
    }
    if allowed(request.user, "contactmessage"):
        context["requests"] = ContactMessage.objects.filter(deal__isnull=True).exclude(stage="done").order_by("-created_at")[:8]
    return render(request, "admin/crm.html", context)


class ConversionForm(forms.Form):
    customer = forms.ModelChoiceField(Customer.objects.all(), required=False, label="انتخاب مشتری",
                                      empty_label="ایجاد پرونده جدید از اطلاعات درخواست")
    title = forms.CharField(max_length=240, label="موضوع فرصت فروش")
    next_action = forms.CharField(max_length=240, label="اقدام بعدی")


@require_http_methods(["GET", "POST"])
@transaction.atomic
def convert(request, pk):
    user = request.user
    if not (user.has_perms(["keac.change_contactmessage", "keac.add_deal"])
            and allowed(user, "customer") and allowed(user, "deal")):
        raise PermissionDenied
    entry = get_object_or_404(ContactMessage.objects.select_for_update(), pk=pk)
    existing = Deal.objects.filter(source=entry).first()
    if existing:
        return redirect("admin:keac_deal_change", existing.pk)
    match = Q(pk__in=[])
    if entry.phone:
        match |= Q(phone=entry.phone)
    if entry.email:
        match |= Q(email__iexact=entry.email)
    candidates = Customer.objects.filter(match)
    form = ConversionForm(request.POST if request.method == "POST" else None, initial={
        "title": entry.get_service_display(), "next_action": "تماس اولیه و بررسی نیاز مشتری",
    })
    if not user.has_perm("keac.add_customer"):
        form.fields["customer"].required = True
        form.fields["customer"].empty_label = "یک مشتری انتخاب کنید"
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        customer = data["customer"]
        if not customer and not user.has_perm("keac.add_customer"):
            raise PermissionDenied
        if not customer:
            customer = Customer.objects.create(name=entry.name, phone=entry.phone, email=entry.email)
        deal = Deal.objects.create(source=entry, customer=customer, title=data["title"],
                                   service=entry.service, owner=user, next_action=data["next_action"],
                                   due=timezone.now() + timedelta(days=1))
        entry.stage = ContactMessage.Stage.OPEN
        entry.save(update_fields=["stage"])
        messages.success(request, "فرصت ثبت شد. موعد پیش‌فرض پیگیری فرداست و قابل تغییر است.")
        return redirect("admin:keac_deal_change", deal.pk)
    return render(request, "admin/convert.html", {
        **admin.site.each_context(request), "title": "تبدیل درخواست به فرصت فروش",
        "entry": entry, "form": form, "candidates": candidates,
    })
