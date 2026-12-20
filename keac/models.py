from django.db import models

from .catalog import SERVICES


class Project(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "در حال اجرا"
        COMPLETE = "complete", "انجام‌شده"

    title = models.CharField("عنوان", max_length=160)
    description = models.TextField("شرح پروژه")
    status = models.CharField("وضعیت", max_length=8, choices=Status.choices)
    published = models.BooleanField("نمایش در سایت", default=False)

    def __str__(self):
        return self.title


class Product(models.Model):
    title = models.CharField("نام محصول", max_length=160)
    description = models.TextField("معرفی محصول")
    published = models.BooleanField("نمایش در سایت", default=False)

    def __str__(self):
        return self.title


class ContactMessage(models.Model):
    TOPICS = [(key, item["title"]) for key, item in SERVICES.items()] + [
        ("simorgh", "سیمرغ سلامت"), ("general", "مشاوره عمومی"),
    ]
    service = models.CharField("نوع خدمت", max_length=32, choices=TOPICS, default="general")
    name = models.CharField("نام و نام خانوادگی", max_length=120)
    email = models.EmailField("ایمیل", blank=True)
    phone = models.CharField("شماره تماس", max_length=24, blank=True)
    message = models.TextField("متن پیام", max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name



class CompanyDocument(models.Model):
    class Kind(models.TextChoices):
        LICENSE = "license", "مجوز و گواهی"
        RESUME = "resume", "رزومه شرکت"
        PORTFOLIO = "portfolio", "سوابق و نمونه‌کار"
        OTHER = "other", "سایر اسناد"

    title = models.CharField("عنوان سند", max_length=160)
    kind = models.CharField("نوع سند", max_length=16, choices=Kind.choices)
    summary = models.TextField("توضیح", blank=True, max_length=1200)
    file = models.FileField("فایل سند (PDF یا تصویر)", upload_to="company-documents/%Y/%m/")
    published = models.BooleanField("نمایش در سایت", default=False)
    sort_order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)

    def __str__(self):
        return self.title
