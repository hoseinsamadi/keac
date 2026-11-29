import os

from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render

from .models import ContactMessage, Product, Project


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "email", "phone", "message")


def http_index(request):
    return render(request, "index.html")


def team(request):
    return render(request, "team.html")


def services(request):
    return render(request, "services.html")


def projects(request):
    published = Project.objects.filter(published=True).order_by("-pk")
    groups = [
        (label, published.filter(status=status))
        for status, label in Project.Status.choices
    ]
    return render(request, "projects.html", {"groups": groups})


def products(request):
    return render(request, "products.html", {
        "products": Product.objects.filter(published=True).order_by("-pk"),
    })


def contact(request):
    form = ContactForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "پیام شما ثبت شد.")
        return redirect("contact")
    return render(request, "contact.html", {
        "form": form,
        "address": os.getenv(
            "KEAC_ADDRESS",
            "قزوین، غیاث‌آباد، بلوار آزادگان، بلوار ارتباطات، پلاک ۵۳۲، "
            "مجتمع سپهر، بلوک ۵، طبقه چهارم، واحد جنوبی",
        ),
        "address_from_directory": not os.getenv("KEAC_ADDRESS"),
        "email": os.getenv("KEAC_EMAIL", ""),
        "phone": os.getenv("KEAC_PHONE", ""),
    })

