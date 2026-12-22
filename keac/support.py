from django import forms
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from django.utils import timezone
from .models import Feedback, SupportAccount, Ticket, Equipment, Contract, Maintenance


class PortalLogin(LoginView):
    template_name = "support.html"
    next_page = reverse_lazy("support")
    redirect_authenticated_user = True


class NewTicket(forms.ModelForm):
    body = forms.CharField(label="شرح مشکل", max_length=4000, widget=forms.Textarea(attrs={"rows": 5}))

    class Meta:
        model = Ticket
        fields = ("subject", "category", "priority", "equipment", "contract", "location", "body")

    def __init__(self, *args, customer, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["equipment"].queryset = Equipment.objects.filter(customer=customer)
        self.fields["contract"].queryset = Contract.objects.filter(
            customer=customer, enabled=True, start__lte=today, end__gte=today)
        self.fields["contract"].help_text = "برای تجهیز دارای قرارداد، قرارداد فعال آن خودکار انتخاب می‌شود."

    def clean(self):
        data = super().clean()
        asset = data.get("equipment")
        contract = data.get("contract")
        available = self.fields["contract"].queryset
        if asset and asset.contract_id:
            if contract and asset.contract_id != contract.pk:
                self.add_error("contract", "قرارداد با تجهیز انتخابی مطابقت ندارد.")
            elif not contract:
                data["contract"] = available.filter(pk=asset.contract_id).first()
        elif not contract and available.count() == 1:
            data["contract"] = available.first()
        return data


class Reply(forms.Form):
    body = forms.CharField(label="متن پاسخ", max_length=4000, widget=forms.Textarea(attrs={"rows": 4}))


class StaffReply(Reply):
    state = forms.ChoiceField(label="وضعیت پس از ثبت", choices=Ticket.State.choices)
    agent = forms.ModelChoiceField(label="کارشناس مسئول", queryset=User.objects.none(),
                                   required=False, empty_label="بدون کارشناس")

    def __init__(self, *args, dispatch=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not dispatch:
            del self.fields["agent"]
        else:
            agents = User.objects.with_perm("keac.handle_ticket") | User.objects.with_perm("keac.dispatch_ticket")
            self.fields["agent"].queryset = agents.filter(is_staff=True, is_active=True).order_by("username")
            self.fields["body"].required = False

    def clean(self):
        data = super().clean()
        if not data.get("body") and not self.has_changed():
            raise forms.ValidationError("پاسخ بنویسید یا وضعیت و مسئول تیکت را تغییر دهید.")
        return data


@never_cache
@login_required(login_url="support_login")
@require_http_methods(["GET", "POST"])
@transaction.atomic
def portal(request, pk=None, create=False):
    user = request.user
    dispatch = user.is_staff and user.has_perm("keac.dispatch_ticket")
    staff = dispatch or (user.is_staff and user.has_perm("keac.handle_ticket"))
    tickets = Ticket.objects.all()
    customer = None
    if not staff:
        account = SupportAccount.objects.select_related("customer").filter(user=user).first()
        if not account or user.is_staff:
            return render(request, "support.html", {"denied": True}, status=403)
        customer = account.customer
        tickets = tickets.filter(customer=customer)
    elif not dispatch:
        tickets = tickets.filter(agent=user)
    context = {"staff": staff, "dispatch": dispatch, "customer": customer, "states": Ticket.State.choices}
    data = request.POST if request.method == "POST" else None
    if create:
        if staff:
            raise PermissionDenied
        form = NewTicket(data, customer=customer)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.customer, ticket.creator = customer, user
            ticket.save()
            ticket.set_deadlines()
            ticket.events.create(author=user, body=form.cleaned_data["body"], state=ticket.state)
            return redirect("ticket", pk=ticket.pk)
        context.update(create=True, form=form)
    elif pk:
        ticket = get_object_or_404(tickets.select_for_update(), pk=pk)
        if staff:
            form = StaffReply(data, dispatch=dispatch, initial={"state": ticket.state, "agent": ticket.agent_id})
        else:
            form = Reply(data)
        action = request.POST.get("action")
        if action == "rate":
            score = request.POST.get("score")
            if staff or ticket.state not in ("solved", "closed") or score not in ("1","2","3","4","5"):
                raise PermissionDenied
            Feedback.objects.get_or_create(ticket=ticket, defaults={"score": int(score)})
            return redirect("ticket", pk=ticket.pk)
        close = not staff and action == "close" and ticket.state != "closed"
        if close or form.is_valid():
            text = "مشتری تیکت را بست." if close else form.cleaned_data["body"]
            if staff:
                ticket.state = form.cleaned_data["state"]
                now = timezone.now()
                if text and not ticket.responded:
                    ticket.responded = now
                    ticket.responder = user
                if ticket.state == "solved" and not ticket.resolved:
                    ticket.resolved = now
                    ticket.resolver = user
                if dispatch:
                    agent = form.cleaned_data["agent"]
                    if ticket.agent != agent:
                        ticket.agent = agent
                        if agent and ticket.state == "new":
                            ticket.state = "active"
                        text = (f"ارجاع به {agent.get_full_name() or agent.username}" if agent else "حذف ارجاع") + "\n" + text
            else:
                ticket.state = "closed" if close else ("active" if ticket.agent_id else "new")
            ticket.save()
            ticket.events.create(author=user, staff=staff, body=text or "تغییر وضعیت تیکت", state=ticket.state)
            return redirect("ticket", pk=ticket.pk)
        context.update(ticket=ticket, events=ticket.events.select_related("author"), form=form)
    else:
        if dispatch and request.GET.get("customer", "").isdecimal() and len(request.GET["customer"]) < 16:
            tickets = tickets.filter(customer_id=request.GET["customer"])
        if customer:
            context["contracts"] = Contract.objects.filter(customer=customer, enabled=True)
            context["visits"] = Maintenance.objects.filter(equipment__customer=customer, enabled=True).select_related("equipment")[:5]
        counts = tickets.aggregate(total=Count("pk"), waiting=Count("pk", filter=Q(state="wait")),
            active=Count("pk", filter=Q(state__in=["new","active"])),
            done=Count("pk", filter=Q(state__in=["solved","closed"])))
        query = request.GET.get("q", "").strip()[:120]
        state = request.GET.get("state", "")
        if query:
            match = Q(subject__icontains=query) | Q(location__icontains=query) | Q(customer__name__icontains=query)
            if query.isdecimal() and len(query) < 16:
                match |= Q(pk=int(query))
            tickets = tickets.filter(match)
        if state in Ticket.State.values:
            tickets = tickets.filter(state=state)
        if dispatch and request.GET.get("unassigned"):
            tickets = tickets.filter(agent=None).exclude(state__in=["closed", "solved"])
        context.update(counts=counts, query=query, state=state,
                       page=Paginator(tickets.select_related("customer", "agent"), 15).get_page(request.GET.get("page")))
    return render(request, "support.html", context)
