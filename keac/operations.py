from datetime import timedelta

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import Contract, Customer, Equipment, Maintenance, ServiceLog, Ticket


def operations(request):
    if not request.user.has_perms(["keac.view_contract", "keac.view_equipment", "keac.view_maintenance"]):
        raise PermissionDenied
    customer = None
    contracts = Contract.objects.filter(enabled=True).select_related("customer")
    assets = Equipment.objects.all()
    plans = Maintenance.objects.filter(enabled=True).select_related("equipment__customer", "agent")
    tickets = Ticket.objects.filter(contract__isnull=False)
    key = request.GET.get("customer", "")
    if key.isdecimal() and len(key) <= 15:
        customer = get_object_or_404(Customer, pk=int(key))
        contracts = contracts.filter(customer=customer)
        assets = assets.filter(customer=customer)
        plans = plans.filter(equipment__customer=customer)
        tickets = tickets.filter(customer=customer)
    today = timezone.localdate()
    alerts = [c for c in contracts if c.status in ("نزدیک پایان", "منقضی")]
    context = {
        **admin.site.each_context(request), "title": "قراردادها و نگهداری",
        "customer": customer, "today": today, "alerts": alerts,
        "active": contracts.filter(start__lte=today, end__gte=today).count(),
        "asset_count": assets.count(), "late": plans.filter(due__lt=today).count(),
        "plans": plans.filter(due__lte=today + timedelta(days=30)),
    }
    if request.user.has_perm("keac.dispatch_ticket"):
        results = []
        now = timezone.now()
        for title, actual, limit in [("اولین پاسخ", "responded", "response_due"),
                                     ("اولین رفع مشکل", "resolved", "resolution_due")]:
            measured = tickets.filter(**{limit + "__isnull": False})
            ontime = Q(**{actual + "__lte": F(limit)})
            missed = Q(**{actual + "__gt": F(limit)}) | Q(**{actual + "__isnull": True, limit + "__lt": now})
            measured = measured.exclude(state="closed", **{actual + "__isnull": True})
            stats = measured.aggregate(ok=Count("pk", filter=ontime), late=Count("pk", filter=missed))
            total = stats["ok"] + stats["late"]
            results.append(dict(stats, title=title, rate=round(100 * stats["ok"] / total) if total else None))
        context["results"] = results
        context["breaches"] = tickets.exclude(state__in=["closed", "solved"]).filter(
            Q(responded=None, response_due__lt=now) | Q(resolved=None, resolution_due__lt=now)
        ).select_related("customer").order_by("created")
    return render(request, "admin/operations.html", context)


class ReportForm(forms.Form):
    scheduled = forms.DateField(widget=forms.HiddenInput, input_formats=["%Y-%m-%d"])
    report = forms.CharField(label="اقدامات انجام‌شده و نتیجه", widget=forms.Textarea, max_length=5000)


@require_http_methods(["GET", "POST"])
@transaction.atomic
def complete_service(request, pk):
    if not request.user.has_perms(["keac.change_maintenance", "keac.add_servicelog"]):
        raise PermissionDenied
    plan = get_object_or_404(Maintenance.objects.select_for_update(), pk=pk, enabled=True)
    form = ReportForm(request.POST if request.method == "POST" else None, initial={"scheduled": plan.due.isoformat()})
    if form.is_valid():
        if form.cleaned_data["scheduled"] != plan.due or plan.servicelog_set.filter(scheduled=plan.due).exists():
            form.add_error(None, "این نوبت تغییر کرده یا قبلاً ثبت شده است. برنامه را دوباره باز کنید.")
        else:
            ServiceLog.objects.create(plan=plan, scheduled=plan.due, author=request.user, report=form.cleaned_data["report"])
            plan.due = max(plan.due, timezone.localdate()) + timedelta(days=plan.interval)
            plan.save(update_fields=["due"])
            messages.success(request, "گزارش ذخیره و نوبت بعدی تنظیم شد.")
            return redirect("admin:keac_maintenance_changelist")
    return render(request, "admin/operations.html", {
        **admin.site.each_context(request), "title": "ثبت گزارش سرویس", "form": form, "plan": plan,
    })
