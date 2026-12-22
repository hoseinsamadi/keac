import os
import re

from django import forms
from django.http import Http404, HttpResponse
from .catalog import SERVICES
from django.contrib import messages
from django.shortcuts import redirect, render, get_object_or_404
from django.http import FileResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django.urls import reverse

from .models import Category, Post, CompanyDocument, ContactMessage, Product, Project


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("service", "name", "phone", "email", "message")
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone": forms.TextInput(attrs={"type": "tel", "dir": "ltr", "autocomplete": "tel"}),
            "email": forms.EmailInput(attrs={"dir": "ltr", "autocomplete": "email"}),
            "message": forms.Textarea(attrs={"rows": 4, "aria-describedby": "brief"}),
        }

    def clean_phone(self):
        value = self.cleaned_data["phone"].translate(str.maketrans(
            "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        value = re.sub(r"[ ()-]", "", value)
        if value and not re.fullmatch(r"\+?[0-9]{8,15}", value):
            raise forms.ValidationError("شماره تماس را با ۸ تا ۱۵ رقم وارد کنید.")
        return value

    def clean(self):
        data = super().clean()
        if not self.errors and not (data.get("phone") or data.get("email")):
            raise forms.ValidationError("برای پاسخ به درخواست، شماره تماس یا ایمیل را وارد کنید.")
        return data


def http_index(request):
    return render(request, "index.html")


def about(request):
    documents = CompanyDocument.objects.filter(published=True).order_by("sort_order", "-created_at")
    return render(request, "about.html", {"company_documents": documents})


def team(request):
    return render(request, "team.html")


def services(request):
    return render(request, "services.html")


def service_detail(request, slug):
    if slug not in SERVICES:
        raise Http404
    return render(request, "services.html", {"service": SERVICES[slug], "slug": slug})


def projects(request):
    published = Project.objects.filter(published=True).order_by("-pk")
    groups = [
        (label, published.filter(status=status))
        for status, label in Project.Status.choices
    ]
    return render(request, "projects.html", {"groups": groups})


def products(request):
    return render(request, "products.html", {
        "products": Product.objects.filter(published=True).order_by("position", "-pk"),
    })


def product(request, **lookup):
    item = get_object_or_404(Product, published=True, **lookup)
    if item.slug and "pk" in lookup:
        return redirect(item)
    return render(request, "products.html", {"item": item})


@require_safe
def product_image(request, filename):
    items = Product.objects.all() if request.user.has_perm("keac.view_product") else Product.objects.filter(published=True)
    item = get_object_or_404(items, image="products/" + filename)
    try:
        response = FileResponse(item.image.open("rb"))
    except FileNotFoundError:
        raise Http404
    response["Cache-Control"] = "private, no-cache"
    return response


@never_cache
def contact(request):
    topic = request.GET.get("service")
    initial = {"service": topic if topic in SERVICES else "general"}
    if request.GET.get("product") == "simorgh":
        initial.update(service="simorgh", message="مایلم با امکانات پلتفرم سیمرغ سلامت آشنا شوم. لطفاً برای هماهنگی معرفی محصول با من تماس بگیرید.")
    elif re.fullmatch(r"[0-9]{1,15}", request.GET.get("product_id", "")):
        selected = Product.objects.filter(pk=request.GET["product_id"], published=True).first()
        if selected:
            initial["message"] = f"برای آشنایی با امکانات {selected.title} درخواست مشاوره دارم."
    briefs = {key: item["brief"] for key, item in SERVICES.items()}
    briefs.update(
        general="هدف و نیازتان را توضیح دهید تا تیم مناسب را برای مشاوره انتخاب کنیم.",
        simorgh="بگویید کدام بخش سیمرغ را می‌خواهید ببینید. اطلاعات شخصی سلامت را وارد نکنید.",
    )
    form = ContactForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "پیام شما ثبت شد.")
        return redirect("contact")
    return render(request, "contact.html", {
        "form": form,
        "briefs": briefs,
        "brief": briefs.get(form["service"].value(), briefs["general"]),
        "pin": os.getenv("KEAC_MAP_PIN", "").strip(),
        "map_address": os.getenv("KEAC_ADDRESS") or "قزوین، غیاث‌آباد، بلوار ارتباطات",
        "address": os.getenv(
            "KEAC_ADDRESS",
            "قزوین، غیاث‌آباد، بلوار آزادگان، بلوار ارتباطات، پلاک ۵۳۲، "
            "مجتمع سپهر، بلوک ۵، طبقه چهارم، واحد جنوبی",
        ),
        "address_from_directory": not os.getenv("KEAC_ADDRESS"),
        "email": os.getenv("KEAC_EMAIL", ""),
        "phone": os.getenv("KEAC_PHONE", ""),
    })



def robots_txt(request):
    body = "User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /media/\nSitemap: " + request.build_absolute_uri("/sitemap.xml") + "\n"
    return HttpResponse(body, content_type="text/plain; charset=utf-8")


def sitemap_xml(request):
    from django.utils.html import escape
    paths = [reverse(name) for name in ("home", "services", "projects", "products", "about", "team", "contact", "magazine")]
    paths.extend(item.get_absolute_url() for item in Product.objects.filter(published=True))
    paths.extend(item.get_absolute_url() for item in Post.live().filter(indexed=True))
    paths.extend(reverse("service_detail", args=[slug]) for slug in SERVICES)
    urls = "".join(f"<url><loc>{escape(request.build_absolute_uri(path))}</loc></url>" for path in paths)
    return HttpResponse('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + "</urlset>", content_type="application/xml; charset=utf-8")


@never_cache
@require_safe
def document(request, filename):
    documents = CompanyDocument.objects.all()
    if not request.user.has_perm("keac.view_companydocument"):
        documents = documents.filter(published=True)
    doc = get_object_or_404(documents, file="company-documents/" + filename)
    try:
        stream = doc.file.open("rb")
    except FileNotFoundError:
        raise Http404
    response = FileResponse(stream, as_attachment=True, content_type="application/octet-stream")
    response["X-Robots-Tag"] = "noindex"
    return response


def magazine(request):
    from django.core.paginator import Paginator
    from django.db.models import Q

    posts = Post.live()
    categories = Category.objects.filter(pk__in=posts.values("category_id"))
    query = request.GET.get("q", "").strip()[:100]
    kind = request.GET.get("kind", "")
    category = request.GET.get("category", "")
    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(summary__icontains=query) | Q(body__icontains=query))
    if kind in Post.Kind.values:
        posts = posts.filter(kind=kind)
    if category.isascii() and category.isdigit() and len(category) < 10:
        posts = posts.filter(category_id=int(category))
    page = Paginator(posts, 7).get_page(request.GET.get("page"))
    return render(request, "magazine.html", {
        "posts": page, "categories": categories, "query": query, "kind": kind,
        "category": category, "filtered": bool(query or category or kind),
    })


def post(request, slug):
    item = get_object_or_404(Post.live(), slug=slug)
    related = Post.live().filter(category=item.category).exclude(pk=item.pk)[:3]
    return render(request, "magazine.html", {"item": item, "related": related})


@require_safe
def cover(request, filename):
    posts = Post.objects.all() if request.user.has_perm("keac.view_post") else Post.live()
    item = get_object_or_404(posts, cover="magazine/" + filename)
    try:
        stream = item.cover.open("rb")
    except FileNotFoundError:
        raise Http404
    response = FileResponse(stream)
    response["Cache-Control"] = "private, no-cache"
    return response
