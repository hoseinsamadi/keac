from pathlib import Path
from datetime import timedelta
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.db import models

from .catalog import SERVICES


class Project(models.Model):
    class Meta:
        verbose_name = "پروژه"
        verbose_name_plural = "پروژه‌ها"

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
    class Meta:
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"

    slug = models.SlugField("نشانی کوتاه", allow_unicode=True, unique=True, blank=True, null=True, max_length=160)
    tagline = models.CharField("زیرعنوان", max_length=150, blank=True)
    features = models.TextField("امکانات", blank=True, help_text="هر قابلیت را در یک خط بنویسید.")
    website = models.URLField("وب‌سایت محصول", blank=True, help_text="نشانی کامل با https://")
    image = models.ImageField("تصویر محصول", upload_to="products/%Y/%m/", blank=True)
    position = models.PositiveSmallIntegerField("ترتیب نمایش", default=10)

    def clean(self):
        super().clean()
        if self.website and not self.website.startswith(("https://", "http://")):
            raise ValidationError({"website": "نشانی وب معتبر وارد کنید."})
        if self.image and not self.image._committed:
            from PIL import Image
            image = Image.open(self.image.file)
            self.image.seek(0)
            if image.format not in ("JPEG", "PNG", "WEBP") or self.image.size > 8388608:
                raise ValidationError({"image": "تصویر JPG، PNG یا WebP تا ۸ مگابایت مجاز است."})

    def get_absolute_url(self):
        if self.slug:
            return reverse("product", args=[self.slug])
        return reverse("product_id", args=[self.pk])

    @property
    def feature_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]

    title = models.CharField("نام محصول", max_length=160)
    description = models.TextField("معرفی محصول")
    published = models.BooleanField("نمایش در سایت", default=False)

    def __str__(self):
        return self.title


class ContactMessage(models.Model):
    class Meta:
        verbose_name = "درخواست مشاوره"
        verbose_name_plural = "درخواست‌های مشاوره"

    class Stage(models.TextChoices):
        NEW = "new", "جدید"
        OPEN = "open", "در حال پیگیری"
        DONE = "done", "رسیدگی‌شده"

    stage = models.CharField("وضعیت پیگیری", max_length=8, choices=Stage.choices, default=Stage.NEW)
    note = models.TextField("یادداشت داخلی", blank=True)
    TOPICS = [(key, item["title"]) for key, item in SERVICES.items()] + [
        ("simorgh", "سیمرغ سلامت"), ("general", "مشاوره عمومی"),
    ]
    service = models.CharField("نوع خدمت", max_length=32, choices=TOPICS, default="general")
    name = models.CharField("نام و نام خانوادگی", max_length=120)
    email = models.EmailField("ایمیل", blank=True)
    phone = models.CharField("شماره تماس", max_length=24, blank=True)
    message = models.TextField("متن پیام", max_length=3000)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)

    def __str__(self):
        return self.name



class CompanyDocument(models.Model):
    class Meta:
        verbose_name = "سند"
        verbose_name_plural = "مجوزها و رزومه"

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

    def clean(self):
        super().clean()
        if self.file and not self.file._committed:
            signatures = {".pdf": b"%PDF-", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff",
                          ".png": b"\x89PNG\r\n\x1a\n"}
            signature = signatures.get(Path(self.file.name).suffix.lower())
            header = self.file.read(8)
            self.file.seek(0)
            if not signature or not header.startswith(signature) or self.file.size > 8 * 1024 * 1024:
                raise ValidationError({"file": "فقط PDF، JPG یا PNG تا ۸ مگابایت مجاز است."})


class Category(models.Model):
    name = models.CharField("نام دسته", max_length=80, unique=True)

    class Meta:
        verbose_name = "دسته مجله"
        verbose_name_plural = "دسته‌های مجله"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Post(models.Model):
    class Kind(models.TextChoices):
        ARTICLE = "article", "مقاله"
        NEWS = "news", "خبر"

    title = models.CharField("عنوان", max_length=180)
    slug = models.SlugField("نشانی کوتاه", max_length=180, unique=True, allow_unicode=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="دسته")
    kind = models.CharField("نوع مطلب", choices=Kind.choices, default=Kind.ARTICLE, max_length=10)
    summary = models.TextField("چکیده", max_length=350)
    body = models.TextField("متن مطلب", help_text="بین بندها یک خط خالی بگذارید.")
    cover = models.ImageField("تصویر شاخص", upload_to="magazine/%Y/%m/", blank=True)
    alt = models.CharField("توضیح تصویر", max_length=180, blank=True)
    seo_title = models.CharField("عنوان سئو", max_length=100, blank=True)
    description = models.CharField("توضیحات موتور جست‌وجو", max_length=200, blank=True)
    indexed = models.BooleanField("اجازه نمایش در موتورهای جست‌وجو", default=True)
    featured = models.BooleanField("مطلب منتخب", default=False)
    published = models.BooleanField("انتشار", default=False)
    publish_at = models.DateTimeField("زمان انتشار", default=timezone.now)

    class Meta:
        verbose_name = "مطلب"
        verbose_name_plural = "مقالات و اخبار"
        ordering = ["-featured", "-publish_at", "-pk"]

    def __str__(self):
        return self.title

    @classmethod
    def live(cls):
        return cls.objects.filter(published=True, publish_at__lte=timezone.now()).select_related("category")

    def get_absolute_url(self):
        return reverse("post", args=[self.slug])

    def clean(self):
        super().clean()
        if self.cover and not self.cover._committed:
            from PIL import Image
            with Image.open(self.cover.file) as image:
                if image.format not in ("PNG", "JPEG", "WEBP") or self.cover.size > 8 * 1024 * 1024 or image.width * image.height > 20000000:
                    raise ValidationError({"cover": "تصویر JPG، PNG یا WebP تا ۸ مگابایت و ۲۰ مگاپیکسل انتخاب کنید."})
            self.cover.seek(0)


class Customer(models.Model):
    name = models.CharField("نام مشتری یا سازمان", max_length=180)
    contact = models.CharField("شخص رابط", max_length=120, blank=True)
    phone = models.CharField("شماره تماس", max_length=24, blank=True, db_index=True)
    email = models.EmailField("ایمیل", blank=True)
    address = models.TextField("نشانی", blank=True)
    notes = models.TextField("یادداشت داخلی", blank=True)
    created = models.DateTimeField("تاریخ ثبت", auto_now_add=True)

    class Meta:
        verbose_name = "مشتری"
        verbose_name_plural = "مشتریان"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Deal(models.Model):
    class Stage(models.TextChoices):
        LEAD = "lead", "بررسی اولیه"
        TALK = "talk", "مذاکره"
        OFFER = "offer", "ارسال پیشنهاد"
        WON = "won", "فروش موفق"
        LOST = "lost", "از دست رفته"

    customer = models.ForeignKey(Customer, models.PROTECT, related_name="deals", verbose_name="مشتری")
    source = models.OneToOneField(ContactMessage, models.PROTECT, null=True, blank=True, editable=False)
    title = models.CharField("موضوع فرصت", max_length=240)
    service = models.CharField("حوزه فعالیت", choices=ContactMessage.TOPICS, max_length=32, default="general")
    owner = models.ForeignKey("auth.User", models.SET_NULL, null=True, blank=True, verbose_name="مسئول فروش",
                              limit_choices_to={"is_staff": True, "is_active": True})
    stage = models.CharField("مرحله فروش", choices=Stage.choices, default=Stage.LEAD, max_length=10, db_index=True)
    amount = models.PositiveBigIntegerField("مبلغ پیشنهادی (تومان)", null=True, blank=True)
    final_amount = models.PositiveBigIntegerField("مبلغ قطعی فروش (تومان)", null=True, blank=True)
    won_on = models.DateField("تاریخ قطعی فروش", null=True, blank=True, db_index=True)
    next_action = models.CharField("اقدام بعدی", max_length=240, blank=True)
    due = models.DateTimeField("موعد پیگیری", null=True, blank=True, db_index=True)
    updated = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        permissions = [("view_bi", "مشاهده و دریافت گزارش‌های مدیریتی شرکت")]
        verbose_name = "فرصت فروش"
        verbose_name_plural = "فرصت‌های فروش"
        ordering = ["-updated", "-pk"]

    def __str__(self):
        return f"{self.customer} | {self.title}"

    def clean(self):
        if self.stage == self.Stage.WON and (not self.won_on or self.final_amount is None):
            raise ValidationError("برای فروش موفق، مبلغ قطعی و تاریخ فروش را مشخص کنید.")


class Negotiation(models.Model):
    deal = models.ForeignKey(Deal, models.CASCADE, related_name="history", verbose_name="فرصت فروش")
    channel = models.CharField("نوع ارتباط", max_length=12, choices=[
        ("call", "تماس تلفنی"), ("meeting", "جلسه"), ("email", "ایمیل"), ("message", "پیام")])
    occurred = models.DateTimeField("زمان مذاکره", default=timezone.now)
    summary = models.TextField("شرح مذاکره و نتیجه")
    author = models.ForeignKey("auth.User", models.SET_NULL, null=True, editable=False, verbose_name="ثبت‌کننده")

    class Meta:
        verbose_name = "مذاکره"
        verbose_name_plural = "سوابق مذاکرات"
        ordering = ["-occurred", "-pk"]

    def __str__(self):
        return self.get_channel_display()


class SupportAccount(models.Model):
    customer = models.ForeignKey(Customer, models.CASCADE, verbose_name="مشتری")
    user = models.OneToOneField("auth.User", models.CASCADE, verbose_name="حساب کاربری",
                                 limit_choices_to={"is_staff": False, "is_superuser": False})

    class Meta:
        verbose_name = "دسترسی پنل مشتری"
        verbose_name_plural = "حساب‌های پشتیبانی مشتریان"

    def __str__(self):
        return f"{self.customer} | {self.user}"


class Contract(models.Model):
    customer = models.ForeignKey(Customer, models.PROTECT, verbose_name="مشتری")
    number = models.CharField("شماره قرارداد", unique=True, max_length=80)
    title = models.CharField("موضوع قرارداد", max_length=180)
    start = models.DateField("شروع")
    end = models.DateField("پایان", db_index=True)
    enabled = models.BooleanField("فعال", default=True)
    warning = models.PositiveSmallIntegerField("هشدار پیش از پایان (روز)", default=30)
    response = models.PositiveIntegerField("مهلت پاسخ (دقیقه)", validators=[MinValueValidator(1)])
    resolution = models.PositiveIntegerField("مهلت رفع (دقیقه)", validators=[MinValueValidator(1)])
    notes = models.TextField("شرایط و توضیحات داخلی", blank=True)

    class Meta:
        verbose_name = "قرارداد پشتیبانی"
        verbose_name_plural = "قراردادهای پشتیبانی"
        ordering = ["end"]

    def __str__(self):
        return f"{self.number} · {self.title}"

    def clean(self):
        if self.start and self.end and self.end < self.start:
            raise ValidationError({"end": "تاریخ پایان پیش از شروع است."})
        if self.pk and (self.equipment_set.exclude(customer_id=self.customer_id).exists() or
                        self.ticket_set.exclude(customer_id=self.customer_id).exists()):
            raise ValidationError("قرارداد دارای تجهیزات یا تیکت را نمی‌توان به مشتری دیگر منتقل کرد.")

    @property
    def days(self):
        return (self.end - timezone.localdate()).days

    @property
    def status(self):
        if not self.enabled:
            return "غیرفعال"
        if self.days < 0:
            return "منقضی"
        if self.start > timezone.localdate():
            return "در انتظار شروع"
        return "نزدیک پایان" if self.days <= self.warning else "فعال"


class Receipt(models.Model):
    contract = models.ForeignKey(Contract, models.PROTECT, verbose_name="قرارداد", null=True, blank=True)
    invoice = models.ForeignKey("Invoice", models.PROTECT, null=True, blank=True, verbose_name="فاکتور")
    cheque = models.CharField("شماره چک", blank=True, max_length=60)
    bank = models.CharField("بانک", blank=True, max_length=80)
    due = models.DateField("سررسید چک", blank=True, null=True)
    state = models.CharField("وضعیت", max_length=10, default="paid", choices=[
        ("paid", "وصول شده"), ("pending", "در انتظار وصول"), ("returned", "برگشتی")])

    def clean(self):
        if not self.invoice_id and not self.contract_id:
            raise ValidationError("فاکتور یا قرارداد را انتخاب کنید.")
        if self.invoice_id:
            bill = Invoice.objects.get(pk=self.invoice_id)
            if not bill.issued or self.contract_id and self.contract_id != bill.contract_id:
                raise ValidationError("فاکتور باید صادر شده و با قرارداد سازگار باشد.")
            self.contract = bill.contract
            if self.state == "paid":
                if self.paid_on and self.paid_on < bill.date:
                    raise ValidationError("وصول پیش از صدور مجاز نیست.")
                if self.amount and self.amount > bill.balance(exclude=self.pk):
                    raise ValidationError("مبلغ بیشتر از مانده فاکتور است.")
        if self.state != "paid" or self.cheque or self.bank or self.due:
            if not (self.cheque and self.bank and self.due):
                raise ValidationError("شماره، بانک و سررسید چک را کامل کنید.")
        if self.state != "paid":
            self.paid_on = None
        elif not self.paid_on or self.paid_on > timezone.localdate():
            raise ValidationError("تاریخ واقعی وصول را وارد کنید.")

    amount = models.PositiveBigIntegerField("مبلغ دریافتی (تومان)", validators=[MinValueValidator(1)])
    paid_on = models.DateField("تاریخ وصول", default=timezone.localdate, db_index=True, null=True, blank=True)
    reference = models.CharField("شناسه یکتای رسید", unique=True, max_length=100)

    class Meta:
        verbose_name = "رسید یا چک"
        verbose_name_plural = "دریافتی‌ها و چک‌ها"
        ordering = ["-paid_on"]
        constraints = [
            models.UniqueConstraint(fields=["bank", "cheque"], condition=~models.Q(cheque=""),
                                    name="unique_bank_cheque"),
        ]

    def __str__(self):
        return self.reference


class Equipment(models.Model):
    customer = models.ForeignKey(Customer, models.PROTECT, verbose_name="مشتری")
    contract = models.ForeignKey(Contract, models.PROTECT, blank=True, null=True, verbose_name="قرارداد")
    code = models.CharField("کد دارایی", max_length=80, unique=True)
    name = models.CharField("نام تجهیز", max_length=120)
    model = models.CharField("برند و مدل", max_length=120, blank=True)
    serial = models.CharField("شماره سریال", max_length=120, blank=True)
    location = models.CharField("محل نصب", max_length=120)
    installed = models.DateField("تاریخ نصب", blank=True, null=True)
    notes = models.TextField("توضیحات فنی داخلی", blank=True)

    class Meta:
        verbose_name = "تجهیز"
        verbose_name_plural = "شناسنامه تجهیزات"

    def __str__(self):
        return f"{self.code} · {self.name} · {self.location}"

    def clean(self):
        if self.contract_id and self.contract.customer_id != self.customer_id:
            raise ValidationError({"contract": "قرارداد به این مشتری تعلق ندارد."})
        if self.pk and Equipment.objects.filter(pk=self.pk).exclude(customer_id=self.customer_id).exists():
            raise ValidationError("مالک تجهیز ثبت‌شده قابل تغییر نیست.")


class Maintenance(models.Model):
    equipment = models.ForeignKey(Equipment, models.PROTECT, verbose_name="تجهیز")
    task = models.CharField("شرح سرویس", max_length=200)
    agent = models.ForeignKey("auth.User", models.SET_NULL, null=True, blank=True,
                              limit_choices_to={"is_staff": True}, verbose_name="کارشناس")
    due = models.DateField("نوبت بعدی", db_index=True)
    interval = models.PositiveSmallIntegerField("دوره (روز)", default=90, validators=[MinValueValidator(1)])
    enabled = models.BooleanField("فعال", default=True)

    class Meta:
        verbose_name = "برنامه سرویس"
        verbose_name_plural = "سرویس‌های دوره‌ای"
        ordering = ["due"]

    def __str__(self):
        return f"{self.equipment} · {self.task}"


class ServiceLog(models.Model):
    plan = models.ForeignKey(Maintenance, models.PROTECT, verbose_name="برنامه")
    scheduled = models.DateField("موعد قبلی")
    completed = models.DateTimeField("زمان انجام", auto_now_add=True)
    author = models.ForeignKey("auth.User", models.PROTECT, verbose_name="ثبت‌کننده")
    report = models.TextField("گزارش عملیات")

    class Meta:
        verbose_name = "گزارش سرویس"
        verbose_name_plural = "سوابق سرویس"
        ordering = ["-completed"]
        constraints = [models.UniqueConstraint(fields=["plan", "scheduled"], name="one_service_per_due")]

    def __str__(self):
        return f"{self.plan} · {self.scheduled}"


class Ticket(models.Model):
    contract = models.ForeignKey(Contract, models.PROTECT, null=True, blank=True, verbose_name="قرارداد")
    equipment = models.ForeignKey(Equipment, models.PROTECT, null=True, blank=True, verbose_name="تجهیز")
    response_due = models.DateTimeField(null=True)
    resolution_due = models.DateTimeField(null=True)
    responder = models.ForeignKey("auth.User", models.SET_NULL, null=True, related_name="+")
    resolver = models.ForeignKey("auth.User", models.SET_NULL, null=True, related_name="+")
    responded = models.DateTimeField(null=True)
    resolved = models.DateTimeField(null=True)

    def set_deadlines(self):
        if self.contract_id:
            self.response_due = self.created + timedelta(minutes=self.contract.response)
            self.resolution_due = self.created + timedelta(minutes=self.contract.resolution)
            self.save(update_fields=["response_due", "resolution_due"])

    @property
    def sla(self):
        for label, deadline, actual in [
            ("اولین پاسخ", self.response_due, self.responded),
            ("رفع مشکل", self.resolution_due, self.resolved),
        ]:
            if deadline:
                if actual:
                    status = "به‌موقع" if actual <= deadline else "با تأخیر"
                elif self.state in ("closed", "solved"):
                    status = "ثبت نشده"
                else:
                    status = "گذشته از مهلت" if timezone.now() > deadline else "در مهلت"
                yield label, deadline, actual, status

    class State(models.TextChoices):
        NEW = "new", "جدید"
        ACTIVE = "active", "در حال بررسی"
        WAIT = "wait", "منتظر پاسخ مشتری"
        SOLVED = "solved", "رفع شده"
        CLOSED = "closed", "بسته"

    customer = models.ForeignKey(Customer, models.PROTECT, verbose_name="مشتری")
    creator = models.ForeignKey("auth.User", models.SET_NULL, null=True, related_name="opened_tickets")
    agent = models.ForeignKey("auth.User", models.SET_NULL, null=True, blank=True, related_name="assigned_tickets")
    subject = models.CharField("عنوان مشکل", max_length=150)
    category = models.CharField("حوزه پشتیبانی", max_length=12, choices=[
        ("network", "شبکه و سرور"), ("cctv", "دوربین مداربسته"), ("other", "سایر خدمات")])
    location = models.CharField("نام شعبه یا محل بروز مشکل", max_length=120, blank=True)
    priority = models.CharField("اولویت", max_length=10, default="normal", choices=[
        ("normal", "عادی"), ("high", "مهم"), ("urgent", "فوری")])
    state = models.CharField(max_length=10, choices=State.choices, default=State.NEW, db_index=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated", "-pk"]
        verbose_name = "تیکت"
        verbose_name_plural = "تیکت‌های پشتیبانی"
        permissions = [("dispatch_ticket", "مدیریت و ارجاع همه تیکت‌ها"),
                       ("handle_ticket", "پاسخ به تیکت‌های ارجاع‌شده")]
        default_permissions = ()

    def __str__(self):
        return f"#{self.pk} {self.subject}"


class Feedback(models.Model):
    ticket = models.OneToOneField(Ticket, models.CASCADE, related_name="feedback")
    score = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        default_permissions = ()
        constraints = [models.CheckConstraint(condition=models.Q(score__range=(1, 5)), name="valid_feedback_score")]


class TicketEvent(models.Model):
    ticket = models.ForeignKey(Ticket, models.CASCADE, related_name="events")
    author = models.ForeignKey("auth.User", models.SET_NULL, null=True)
    staff = models.BooleanField(default=False)
    body = models.TextField(max_length=4000)
    state = models.CharField(max_length=10, choices=Ticket.State.choices)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created", "pk"]
        default_permissions = ()


class Invoice(models.Model):
    number = models.CharField("شماره سند", unique=True, max_length=50)
    customer = models.ForeignKey(Customer, models.PROTECT, verbose_name="مشتری")
    contract = models.ForeignKey(Contract, models.PROTECT, null=True, blank=True, verbose_name="قرارداد")
    issued = models.BooleanField("صدور قطعی", default=False, help_text="تا پیش از صدور، سند پیش‌فاکتور است. پس از صدور اقلام قفل می‌شوند.")
    date = models.DateField("تاریخ سند", default=timezone.localdate)
    due = models.DateField("سررسید پرداخت")
    note = models.TextField("توضیحات", blank=True)

    class Meta:
        ordering = ["-date", "-pk"]
        verbose_name = "سند فروش"
        verbose_name_plural = "پیش‌فاکتورها و فاکتورها"

    def __str__(self):
        return f"{self.number} · {self.customer}"

    def clean(self):
        if self.contract_id and self.contract.customer_id != self.customer_id:
            raise ValidationError("قرارداد متعلق به این مشتری نیست.")
        if self.date and self.due and self.due < self.date:
            raise ValidationError("سررسید باید از تاریخ سند به بعد باشد.")
        if self.issued and self.date and self.date > timezone.localdate():
            raise ValidationError("صدور برای آینده مجاز نیست.")

    @property
    def total(self):
        return sum(item.total for item in self.items.all())

    def balance(self, exclude=None):
        return self.total - sum(r.amount for r in self.receipt_set.all()
                                if r.state == "paid" and r.pk != exclude)


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, models.CASCADE, related_name="items")
    title = models.CharField("شرح کالا یا خدمت", max_length=200)
    quantity = models.PositiveIntegerField("تعداد", default=1, validators=[MinValueValidator(1)])
    price = models.PositiveBigIntegerField("فی واحد (تومان)", validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = "ردیف"
        verbose_name_plural = "اقلام سند"

    @property
    def total(self):
        return self.quantity * self.price


class Expense(models.Model):
    title = models.CharField("شرح هزینه", max_length=160)
    category = models.CharField("گروه هزینه", max_length=80)
    date = models.DateField("تاریخ هزینه", default=timezone.localdate)
    amount = models.PositiveBigIntegerField("مبلغ (تومان)", validators=[MinValueValidator(1)])
    contract = models.ForeignKey(Contract, models.PROTECT, null=True, blank=True, verbose_name="قرارداد")

    class Meta:
        ordering = ["-date", "-pk"]
        verbose_name = "هزینه"
        verbose_name_plural = "هزینه‌ها"

    def __str__(self):
        return self.title
