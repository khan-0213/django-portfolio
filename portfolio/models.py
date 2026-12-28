from django.core.files.storage import default_storage
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify


def _delete_replaced_file(instance, field_name, old_name):
    """Rasm almashtirilsa yoki o'chirilsa — eski faylni diskdan ham o'chiradi."""
    if not old_name:
        return
    field_file = getattr(instance, field_name, None)
    new_name = field_file.name if field_file else ""
    if old_name != new_name:
        default_storage.delete(old_name)


class Profile(models.Model):
    """Sayt egasining shaxsiy ma'lumotlari (faqat bitta yozuv)."""

    full_name = models.CharField("To'liq ism", max_length=120, blank=True)
    role = models.CharField("Kasb / yo'nalish", max_length=160, blank=True)
    tagline = models.TextField(
        "Qisqa shior",
        blank=True,
        help_text="Bosh sahifadagi katta matn ostida ko'rinadi. 1-2 gap yozing.",
    )
    about = models.TextField(
        "Men haqimda",
        blank=True,
        help_text="O'zingiz, tajribangiz va maqsadlaringiz haqida yozing.",
    )
    photo = models.ImageField(
        "Rasm",
        upload_to="profile/",
        blank=True,
        null=True,
        help_text="Vertikal (masalan 4:5) portret rasm eng yaxshi ko'rinadi.",
    )
    email = models.EmailField("Email", blank=True)
    phone = models.CharField("Telefon", max_length=40, blank=True)
    location = models.CharField("Joylashuv", max_length=120, blank=True)
    github_url = models.URLField("GitHub", blank=True)
    telegram_url = models.URLField("Telegram", blank=True)
    linkedin_url = models.URLField("LinkedIn", blank=True)
    instagram_url = models.URLField("Instagram", blank=True)
    updated_at = models.DateTimeField("Oxirgi tahrir", auto_now=True)

    class Meta:
        verbose_name = "Profil"
        verbose_name_plural = "Profil"

    def __str__(self):
        return self.full_name or "Profil"

    def save(self, *args, **kwargs):
        old_photo = None
        if self.pk:
            old_photo = (
                Profile.objects.filter(pk=self.pk).values_list("photo", flat=True).first()
            )

        # Profil faqat bitta bo'ladi: har doim 1-raqamli yozuvga saqlanadi.
        self.pk = 1
        super().save(*args, **kwargs)

        # Yangi rasm yuklansa yoki rasm o'chirilsa — eski fayl qolmasin.
        _delete_replaced_file(self, "photo", old_photo)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Skill(models.Model):
    class Category(models.TextChoices):
        BACKEND = "backend", "Backend"
        FRONTEND = "frontend", "Frontend"
        DATABASE = "database", "Ma'lumotlar bazasi"
        TOOLS = "tools", "Asboblar va boshqa"

    CATEGORY_ICONS = {
        Category.BACKEND: "bi-hdd-stack",
        Category.FRONTEND: "bi-palette",
        Category.DATABASE: "bi-database",
        Category.TOOLS: "bi-tools",
    }

    name = models.CharField("Ko'nikma nomi", max_length=80)
    category = models.CharField(
        "Yo'nalish",
        max_length=20,
        choices=Category.choices,
        default=Category.BACKEND,
    )
    level = models.PositiveSmallIntegerField(
        "Daraja (%)",
        default=70,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="0 dan 100 gacha bo'lgan son.",
    )
    icon = models.CharField(
        "Ikonka",
        max_length=60,
        default="bi-code-slash",
        blank=True,
        help_text="Bootstrap Icons klassi, masalan: bi-code-slash. Ro'yxat: icons.getbootstrap.com",
    )
    order = models.PositiveSmallIntegerField(
        "Tartib",
        default=0,
        help_text="Kichik son yuqorida turadi.",
    )

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Ko'nikma"
        verbose_name_plural = "Ko'nikmalar"

    def __str__(self):
        return f"{self.name} ({self.level}%)"

    @property
    def category_icon(self):
        return self.CATEGORY_ICONS.get(self.category, "bi-stars")


class Project(models.Model):
    title = models.CharField("Nomi", max_length=140)
    slug = models.SlugField("Slug", max_length=160, unique=True, blank=True)
    short_description = models.CharField(
        "Qisqa tavsif",
        max_length=220,
        help_text="Karta ichida ko'rinadi. 1-2 gap.",
    )
    description = models.TextField(
        "To'liq tavsif",
        help_text="'Batafsil' oynasida ko'rinadi. Vazifa, yechim va natijani yozing.",
    )
    image = models.ImageField(
        "Rasm",
        upload_to="projects/",
        blank=True,
        null=True,
        help_text="Loyihaning skrinshoti yoki muqovasi (16:10 nisbat tavsiya etiladi).",
    )
    technologies = models.CharField(
        "Texnologiyalar",
        max_length=240,
        blank=True,
        help_text="Vergul bilan ajratib yozing, masalan: Django, Bootstrap 5, SQLite.",
    )
    project_url = models.URLField(
        "Jonli havola",
        blank=True,
        help_text="Loyiha internetda joylashgan bo'lsa, havolasini qo'shing.",
    )
    github_url = models.URLField("GitHub havolasi", blank=True)
    featured = models.BooleanField(
        "Tanlangan",
        default=False,
        help_text="Belgilansa, kartada 'Tanlangan' yorlig'i chiqadi.",
    )
    order = models.PositiveSmallIntegerField(
        "Tartib",
        default=0,
        help_text="Kichik son yuqorida turadi.",
    )
    created_at = models.DateTimeField("Qo'shilgan vaqt", auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Ish"
        verbose_name_plural = "Ishlar"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        old_image = None
        if self.pk:
            old_image = (
                Project.objects.filter(pk=self.pk).values_list("image", flat=True).first()
            )

        if not self.slug:
            base = slugify(self.title, allow_unicode=True) or "ish"
            slug = base
            counter = 2
            while (
                Project.objects.filter(slug=slug)
                .exclude(pk=self.pk)
                .exists()
            ):
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

        # Yangi rasm yuklansa — eski rasm fayli diskda qolmasin.
        _delete_replaced_file(self, "image", old_image)

    @property
    def technology_list(self):
        return [
            item.strip()
            for item in self.technologies.replace("\n", ",").split(",")
            if item.strip()
        ]


class ContactMessage(models.Model):
    name = models.CharField("Ism", max_length=100)
    email = models.EmailField("Email")
    subject = models.CharField("Mavzu", max_length=150)
    message = models.TextField("Xabar")
    is_read = models.BooleanField("O'qilgan", default=False)
    created_at = models.DateTimeField("Yuborilgan vaqt", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Xabar"
        verbose_name_plural = "Xabarlar"

    def __str__(self):
        return f"{self.name}: {self.subject}"
