from django.test import TestCase
from django.urls import reverse

from .catalog import SERVICES
from .models import ContactMessage


class ContactTests(TestCase):
    url = reverse("contact")
    data = {"name": "آزمایشی", "message": "بررسی شبکه", "service": "network"}

    def test_preselection(self):
        for key in SERVICES:
            response = self.client.get(self.url, {"service": key})
            self.assertEqual(response.context["form"]["service"].value(), key)
            self.assertEqual(response.context["brief"], SERVICES[key]["brief"])
        response = self.client.get(self.url, {"product": "simorgh"})
        self.assertEqual(response.context["form"]["service"].value(), "simorgh")
        self.assertContains(response, "مایلم")

    def test_phone_only(self):
        response = self.client.post(self.url, {**self.data, "phone": "۰۲۸-۱۲۳۴۵۶۷۸"}, follow=True)
        self.assertContains(response, "پیام شما ثبت شد")
        entry = ContactMessage.objects.get()
        self.assertEqual(entry.phone, "02812345678")
        self.assertEqual(entry.service, "network")

    def test_email_only(self):
        response = self.client.post(self.url, {**self.data, "email": "test@example.com"})
        self.assertRedirects(response, self.url)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_invalid_requests(self):
        for fields in ({}, {"phone": "abc"}, {"email": "bad"}, {"service": "bad", "phone": "12345678"}):
            response = self.client.post(self.url, {**self.data, **fields})
            self.assertTrue(response.context["form"].errors)
        self.assertFalse(ContactMessage.objects.exists())
