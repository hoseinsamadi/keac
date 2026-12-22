from django.test import TestCase
from django.urls import reverse

from .catalog import SERVICES
from .models import ContactMessage, Product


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


class WebsiteTests(TestCase):
    def test_sitemap(self):
        from xml.etree import ElementTree
        from urllib.parse import urlsplit
        root = ElementTree.fromstring(self.client.get("/sitemap.xml").content)
        paths = {urlsplit(node.text).path for node in root.findall(".//{*}loc")}
        self.assertEqual(len(paths), 8 + len(SERVICES) + Product.objects.filter(published=True).count())
        for slug in SERVICES:
            self.assertIn(reverse("service_detail", args=[slug]), paths)
        for path in paths:
            response = self.client.get(path)
            self.assertContains(response, 'rel="canonical"', count=1)
            self.assertContains(response, 'name="description"', count=1)
            self.assertEqual(response["X-Frame-Options"], "DENY")

    def test_cache(self):
        response = self.client.get("/")
        self.assertEqual(self.client.get("/", HTTP_IF_NONE_MATCH=response["ETag"]).status_code, 304)
        self.assertEqual(self.client.get("/", HTTP_ACCEPT_ENCODING="gzip")["Content-Encoding"], "gzip")
        self.assertIn("no-store", self.client.get("/contact/")["Cache-Control"])

    def test_document_visibility(self):
        from tempfile import TemporaryDirectory
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.core.exceptions import ValidationError
        from .models import CompanyDocument
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            doc = CompanyDocument(title="test", kind="license", file=SimpleUploadedFile("bad.pdf", b"bad"))
            with self.assertRaises(ValidationError):
                doc.full_clean()
            doc.file = SimpleUploadedFile("test.pdf", b"%PDF-1.4")
            doc.full_clean()
            doc.save()
            self.assertEqual(self.client.get(doc.file.url).status_code, 404)
            doc.published = True
            doc.save()
            response = self.client.get(doc.file.url)
            self.assertEqual(response.status_code, 200)
            self.assertIn("attachment", response["Content-Disposition"])
            response.close()


class ManagementTests(TestCase):
    def test_dashboard_permissions(self):
        from django.contrib.auth.models import User, Permission
        staff = User.objects.create_user("staff", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="view_project"))
        entry = ContactMessage.objects.create(name="نمونه محرمانه", message="متن تست")
        self.client.force_login(staff)
        page = self.client.get("/admin/")
        self.assertContains(page, "پروژه‌ها")
        self.assertNotContains(page, entry.name)
        self.assertEqual(self.client.get("/admin/keac/contactmessage/").status_code, 403)
        staff.user_permissions.add(Permission.objects.get(codename="view_contactmessage"))
        self.assertContains(self.client.get("/admin/"), entry.name)

    def test_manager(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser("manager"))
        entry = ContactMessage.objects.create(name="آزمایشی", message="متن")
        self.assertContains(self.client.get("/admin/"), "پیشخوان مدیریت")
        for model in ["project", "product", "companydocument", "contactmessage"]:
            self.assertEqual(self.client.get(f"/admin/keac/{model}/").status_code, 200)
        url = f"/admin/keac/contactmessage/{entry.pk}/change/"
        response = self.client.post(url, {"stage": "done", "note": "انجام شد", "message": "ویرایش"})
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual((entry.stage, entry.note, entry.message), ("done", "انجام شد", "متن"))


class MagazineTests(TestCase):
    def setUp(self):
        from .models import Category, Post
        self.post = Post.objects.create(title="خبر شبکه", slug="خبر-شبکه", kind="news",
            category=Category.objects.create(name="شبکه"), summary="چکیده", body="متن خبر",
            seo_title="عنوان اختصاصی", description="شرح اختصاصی")

    def test_publication_and_search(self):
        from datetime import timedelta
        from django.utils import timezone
        url = self.post.get_absolute_url()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.post.published = True
        self.post.publish_at = timezone.now() + timedelta(days=1)
        self.post.save()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.post.publish_at = timezone.now()
        self.post.save()
        self.assertContains(self.client.get(url), "<title>عنوان اختصاصی</title>")
        self.assertContains(self.client.get(url), "شرح اختصاصی")
        self.assertContains(self.client.get("/sitemap.xml"), url)
        self.assertContains(self.client.get("/magazine/", {"kind":"news","q":"شبکه","category":self.post.category_id}), self.post.title)
        self.assertNotContains(self.client.get("/magazine/", {"kind":"article"}), self.post.title)
        self.post.indexed = False
        self.post.save()
        self.assertNotContains(self.client.get("/sitemap.xml"), url)
        self.assertContains(self.client.get(url), "noindex")

    def test_admin_upload(self):
        from tempfile import TemporaryDirectory
        from django.contrib.auth.models import User
        from django.core.files import File
        from django.conf import settings
        self.client.force_login(User.objects.create_superuser("editor"))
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            with open(settings.BASE_DIR / "assets/images/keac-infrastructure.webp", "rb") as image:
                response = self.client.post("/admin/keac/post/add/", {
                    "title":"مقاله", "slug":"upload", "kind":"article", "category":self.post.category_id,
                    "summary":"چکیده", "body":"مطلب", "cover":File(image, name="test.webp"),
                    "publish_at_0":"2025-01-01", "publish_at_1":"12:00:00"})
            self.assertEqual(response.status_code, 302)
            entry = type(self.post).objects.get(slug="upload")
            self.client.logout()
            self.assertEqual(self.client.get(entry.cover.url).status_code, 404)
            entry.published = True
            entry.save()
            image_response = self.client.get(entry.cover.url)
            self.assertEqual(image_response.status_code, 200)
            image_response.close()


class ProductCatalogTests(TestCase):
    def test_admin_product_lifecycle(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser("catalog-admin"))
        response = self.client.post("/admin/keac/product/add/", {
            "title": "محصول نمونه", "description": "توضیح نمونه", "features": "یک\nدو",
            "website": "https://example.org/demo", "position": 3, "published": "on",
        })
        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(title="محصول نمونه")
        self.client.logout()
        for path in ["/products/", product.get_absolute_url()]:
            page = self.client.get(path)
            self.assertContains(page, product.website)
            self.assertContains(page, "<li>دو</li>")
        self.assertContains(self.client.get("/contact/", {"product_id": product.pk}), product.title)
        product.published = False
        product.save()
        self.assertNotContains(self.client.get("/products/"), product.title)
        self.assertEqual(self.client.get(product.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.client.get("/sitemap.xml"), product.get_absolute_url())


class CRMTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_superuser("sales")
        self.client.force_login(self.user)
        self.entry = ContactMessage.objects.create(name="نمونه", phone="09120000000", message="مشاوره")
        self.url = reverse("crm_convert", args=[self.entry.pk])
        self.data = {"title": "شبکه شعب", "next_action": "جلسه"}

    def test_conversion_and_followup(self):
        from .models import Customer, Deal
        self.assertContains(self.client.get(reverse("crm")), self.entry.name)
        self.assertContains(self.client.get(self.url), "ثبت فرصت فروش")
        for _ in range(2):
            self.assertEqual(self.client.post(self.url, self.data).status_code, 302)
        deal = Deal.objects.get()
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(deal.owner, self.user)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.stage, "open")
        self.assertEqual(self.client.get(reverse("admin:keac_deal_change", args=[deal.pk])).status_code, 200)
        self.assertContains(self.client.get(reverse("crm")), "شبکه شعب")
        from django.utils import timezone
        deal.due = timezone.now()
        deal.save()
        self.assertEqual(self.client.get(reverse("crm")).context["overdue"], 1)
        deal.stage = "won"
        deal.save()
        self.assertEqual(self.client.get(reverse("crm")).context["overdue"], 0)

    def test_negotiation_author(self):
        from .models import Customer, Deal, Negotiation
        deal = Deal.objects.create(customer=Customer.objects.create(name="شرکت"), title="پیشنهاد")
        response = self.client.post(reverse("admin:keac_negotiation_add"), {
            "deal": deal.pk, "channel": "meeting", "occurred_0": "2026-12-22",
            "occurred_1": "10:30:00", "summary": "ارسال پیشنهاد مالی",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Negotiation.objects.get().author, self.user)

    def test_existing_customer(self):
        from .models import Customer, Deal
        customer = Customer.objects.create(name="سازمان نمونه", phone=self.entry.phone)
        self.assertContains(self.client.get(self.url), "اطلاعات تماس مشابه")
        self.client.post(self.url, {**self.data, "customer": customer.pk})
        self.assertEqual(Deal.objects.get().customer, customer)
        self.assertEqual(Customer.objects.count(), 1)

    def test_permissions(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_user("other", is_staff=True))
        self.assertEqual(self.client.get(reverse("crm")).status_code, 403)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("crm")).status_code, 302)


class SupportTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User, Permission
        from .models import Customer, SupportAccount
        self.member = User.objects.create_user("member")
        self.other = User.objects.create_user("other")
        self.manager = User.objects.create_user("dispatch", is_staff=True)
        self.agent = User.objects.create_user("agent", is_staff=True)
        self.manager.user_permissions.add(Permission.objects.get(codename="dispatch_ticket"))
        self.agent.user_permissions.add(Permission.objects.get(codename="handle_ticket"))
        for user in [self.member, self.other]:
            SupportAccount.objects.create(user=user, customer=Customer.objects.create(name=user.username))
        self.client.force_login(self.member)
        self.data = {"subject":"قطع تصویر", "body":"تصویر نداریم", "category":"cctv", "priority":"urgent"}
        self.url = self.client.post(reverse("ticket_new"), self.data).url

    def test_isolation(self):
        self.assertContains(self.client.get(self.url), "تصویر نداریم")
        for user in [self.other, self.agent]:
            self.client.force_login(user)
            self.assertNotContains(self.client.get(reverse("support")), "قطع تصویر")
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertEqual(self.client.post(self.url, {"body":"تست"}).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_support_flow(self):
        from .models import Ticket
        self.client.force_login(self.manager)
        self.assertContains(self.client.get(self.url), "کارشناس مسئول")
        self.assertEqual(self.client.post(self.url, {"agent": self.agent.pk, "state":"new","body":""}).status_code, 302)
        self.client.force_login(self.agent)
        self.assertContains(self.client.get(reverse("support")), "قطع تصویر")
        self.client.post(self.url, {"state":"wait","body":"زمان قطعی؟","agent":self.manager.pk})
        ticket = Ticket.objects.get()
        self.assertEqual((ticket.agent, ticket.state), (self.agent, "wait"))
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.url), "زمان قطعی؟")
        self.client.post(self.url, {"body":"صبح","state":"solved"})
        self.assertEqual(Ticket.objects.get().state, "active")
        self.client.post(self.url, {"action":"close"})
        self.assertEqual(Ticket.objects.get().state, "closed")
        self.client.post(self.url, {"body":"هنوز قطع است"})
        self.assertEqual(Ticket.objects.get().state, "active")
        self.assertEqual(ticket.events.count(), 6)


class OperationsTests(TestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        from django.contrib.auth.models import User
        from .models import Customer, Contract, Equipment, SupportAccount
        self.today = timezone.localdate()
        self.admin = User.objects.create_superuser("operations")
        self.member = User.objects.create_user("client")
        self.customer = Customer.objects.create(name="سازمان نمونه")
        SupportAccount.objects.create(customer=self.customer, user=self.member)
        self.contract = Contract.objects.create(customer=self.customer, number="C1", title="شبکه",
            start=self.today, end=self.today + timedelta(days=10), response=30, resolution=180)
        self.asset = Equipment.objects.create(customer=self.customer, code="SW1", name="سوئیچ",
                                              location="شعبه مرکزی", contract=self.contract)
        self.client.force_login(self.admin)

    def test_maintenance(self):
        from .models import Maintenance, ServiceLog
        from datetime import timedelta
        plan = Maintenance.objects.create(equipment=self.asset, task="بازدید", interval=30, due=self.today)
        self.assertContains(self.client.get(reverse("operations")), "C1")
        url = reverse("complete_service", args=[plan.pk])
        self.assertContains(self.client.get(url), "بازدید")
        data = {"scheduled": self.today.isoformat(), "report": "انجام شد"}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.client.post(url, data)
        self.assertEqual(ServiceLog.objects.count(), 1)
        plan.refresh_from_db()
        self.assertEqual(plan.due, self.today + timedelta(days=30))

    def test_sla(self):
        from .models import Ticket
        from datetime import timedelta
        self.client.force_login(self.member)
        self.assertContains(self.client.get(reverse("support")), "C1")
        response = self.client.post(reverse("ticket_new"), {"category":"network","equipment":self.asset.pk,
            "priority":"high","subject":"قطعی","body":"تست"})
        ticket = Ticket.objects.get()
        self.assertEqual(ticket.response_due, ticket.created + timedelta(minutes=30))
        self.assertEqual(ticket.contract, self.contract)
        self.assertContains(self.client.get(response.url), "اولین پاسخ")
        self.client.force_login(self.admin)
        self.client.post(response.url, {"state":"active","agent":self.admin.pk})
        ticket.refresh_from_db()
        self.assertIsNone(ticket.responded)
        ticket.response_due = ticket.created - timedelta(minutes=1)
        ticket.save()
        self.client.post(response.url, {"state":"solved","agent":self.admin.pk,"body":"رفع شد"})
        results = self.client.get(reverse("operations")).context["results"]
        self.assertEqual([r["rate"] for r in results], [0, 100])

    def test_customer_scope(self):
        from .models import Customer, SupportAccount, Ticket
        SupportAccount.objects.filter(user=self.member).update(customer=Customer.objects.create(name="دیگر"))
        self.client.force_login(self.member)
        self.assertNotContains(self.client.get(reverse("ticket_new")), "SW1")
        self.client.post(reverse("ticket_new"), {"category":"network","equipment":self.asset.pk,
            "contract":self.contract.pk,"priority":"high","subject":"قطعی","body":"تست"})
        self.assertFalse(Ticket.objects.exists())
        self.assertEqual(self.client.get(reverse("operations")).status_code, 302)


class BITests(TestCase):
    def test_report(self):
        from io import BytesIO
        from openpyxl import load_workbook
        from django.contrib.auth.models import User
        from django.utils import timezone
        from .models import Customer, Contract, Receipt, Ticket, Deal, SupportAccount
        user = User.objects.create_superuser("director")
        other = User.objects.create_user("limited", is_staff=True)
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("bi"), {"export":"xlsx"}).status_code, 403)
        customer = Customer.objects.create(name="مشتری")
        today = timezone.localdate()
        contract = Contract.objects.create(number="=10+1", title="پشتیبانی", customer=customer,
            start=today, end=today, response=30, resolution=180)
        Receipt.objects.create(contract=contract, reference="ref", amount=3000)
        Deal.objects.create(customer=customer, stage="won", title="فروش", final_amount=9000, won_on=today)
        ticket = Ticket.objects.create(customer=customer, subject="تست", category="network",
            state="solved", resolver=user, resolved=timezone.now())
        member = User.objects.create_user("member")
        SupportAccount.objects.create(customer=customer, user=member)
        self.client.force_login(member)
        for score in ["5","1"]:
            self.client.post(reverse("ticket", args=[ticket.pk]), {"action":"rate", "score":score})
        self.client.force_login(user)
        page = self.client.get(reverse("bi"))
        self.assertEqual(page.context["rating"], 5)
        self.assertEqual(page.context["solved"], 1)
        data = self.client.get(reverse("bi"), {"export":"xlsx"}).content
        book = load_workbook(BytesIO(data))
        self.assertEqual(book.worksheets[0]["B3"].value, 9000)
        self.assertEqual(book.worksheets[0]["B4"].value, 3000)
        self.assertEqual(book.worksheets[2]["A3"].data_type, "s")
        self.assertTrue(self.client.get(reverse("bi"), {"export":"pdf"}).content.startswith(b"%PDF"))


class FinanceTests(TestCase):
    def test_cycle(self):
        from django.contrib.auth.models import User
        from django.core.exceptions import ValidationError
        from django.utils import timezone
        from .models import Customer, Invoice, Receipt, Expense
        from .bi import data_for
        self.client.force_login(User.objects.create_user("staff", is_staff=True))
        self.assertEqual(self.client.get(reverse("finance")).status_code, 403)
        self.client.force_login(User.objects.create_superuser("manager"))
        customer = Customer.objects.create(name="نمونه")
        today = timezone.localdate()
        form = {"customer":customer.pk, "number":"001", "date":today, "due":today,
                "items-TOTAL_FORMS":1, "items-INITIAL_FORMS":0, "items-0-title":"شبکه",
                "items-0-price":500, "items-0-quantity":2, "_save":"save"}
        res = self.client.post(reverse("admin:keac_invoice_add"), form)
        self.assertEqual(res.status_code, 302)
        bill = Invoice.objects.get()
        self.assertEqual(data_for(30)["billed"], 0)
        form.update({"issued":"on", "items-INITIAL_FORMS":1, "items-0-id":bill.items.get().pk})
        url = reverse("admin:keac_invoice_change", args=[bill.pk])
        self.assertEqual(self.client.post(url, form).status_code, 302)
        self.assertEqual(self.client.post(url, form).status_code, 403)
        Expense.objects.create(title="خرید", category="کابل", amount=350)
        r = Receipt(invoice=bill, reference="A", amount=400, state="pending", bank="بانک", cheque="88", due=today)
        r.full_clean()
        r.save()
        self.assertEqual(data_for(30)["received"], 0)
        self.assertEqual(self.client.get(reverse("finance")).context["outstanding"], 1000)
        with self.assertRaises(ValidationError):
            Receipt(invoice=bill, reference="X", amount=400, state="pending",
                    bank=r.bank, cheque=r.cheque, due=today).full_clean()
        r.state, r.paid_on = "paid", today
        r.full_clean()
        r.save()
        self.assertEqual(data_for(30)["received"], 400)
        self.assertEqual(data_for(30)["profit"], 650)
        self.assertEqual(self.client.get(reverse("finance")).context["outstanding"], 600)
        self.assertContains(self.client.get(reverse("finance_document",args=[bill.pk])), "شبکه")
        with self.assertRaises(ValidationError):
            Receipt(invoice=bill, reference="B", amount=601).full_clean()
