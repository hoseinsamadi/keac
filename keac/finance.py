from datetime import timedelta

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Sum, F
from django.shortcuts import render, get_object_or_404
from django.utils import timezone

from .models import Invoice, InvoiceItem, Expense, Receipt


def results(start, end):
    lines = InvoiceItem.objects.filter(invoice__issued=True, invoice__date__range=(start, end))
    billed = lines.aggregate(n=Sum(F("quantity") * F("price")))["n"] or 0
    cost = Expense.objects.filter(date__range=(start, end)).aggregate(n=Sum("amount"))["n"] or 0
    return dict(billed=billed, cost=cost, profit=billed-cost)


def dashboard(request):
    if not request.user.has_perms(["keac.view_invoice", "keac.view_expense", "keac.view_receipt"]):
        raise PermissionDenied
    today = timezone.localdate()
    days = int(request.GET.get("days")) if request.GET.get("days") in ("30","90","365") else 30
    start = today - timedelta(days=days-1)
    bills = Invoice.objects.select_related("customer").prefetch_related("items", "receipt_set")
    debts = []
    for bill in bills.filter(issued=True).order_by("due"):
        amount = bill.balance()
        if amount > 0:
            debts.append((bill, amount))
    cheques = Receipt.objects.exclude(state="paid").select_related("invoice__customer", "contract__customer").order_by("due")
    return render(request, "admin/finance.html", {
        **admin.site.each_context(request), **results(start, today), "title": "امور مالی",
        "days": days, "today": today, "debts": debts, "cheques": cheques,
        "outstanding": sum(n for _, n in debts),
        "late": sum(n for b, n in debts if b.due < today),
        "recent": bills[:8], "expenses": Expense.objects.filter(date__range=(start,today))[:8],
    })


def document(request, pk):
    if not request.user.has_perm("keac.view_invoice"):
        raise PermissionDenied
    bill = get_object_or_404(Invoice.objects.prefetch_related("items"), pk=pk)
    return render(request, "admin/document.html", {"bill": bill})
