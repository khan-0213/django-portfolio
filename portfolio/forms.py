from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .models import ContactMessage, Profile, Project, Skill


class StyledModelForm(forms.ModelForm):
    """ModelForm maydonlariga Bootstrap 5 klasslarini avtomatik qo'shadi."""

    wide_fields = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css_class = "form-check-input"
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css_class = "form-select"
            else:
                css_class = "form-control"

            classes = widget.attrs.get("class", "").split()
            if css_class not in classes:
                classes.append(css_class)
            widget.attrs["class"] = " ".join(classes).strip()

            if isinstance(widget, forms.Textarea):
                widget.attrs.setdefault("rows", 4)


class ProfileForm(StyledModelForm):
    wide_fields = ("tagline", "about", "photo", "location")

    class Meta:
        model = Profile
        fields = (
            "full_name",
            "role",
            "tagline",
            "about",
            "photo",
            "email",
            "phone",
            "location",
            "github_url",
            "telegram_url",
            "linkedin_url",
            "instagram_url",
        )
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Ism Familiya"}),
            "role": forms.TextInput(
                attrs={"placeholder": "Masalan: Django dasturchi"}
            ),
            "tagline": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": "Python va Django bilan tez va ishonchli veb-ilovalar yarataman.",
                }
            ),
            "about": forms.Textarea(
                attrs={
                    "rows": 6,
                    "placeholder": "Salom! Men ...",
                }
            ),
            "photo": forms.ClearableFileInput(
                attrs={
                    "accept": "image/*",
                    "data-image-input": "",
                    "data-preview": "#profilePhotoPreview",
                }
            ),
            "email": forms.EmailInput(attrs={"placeholder": "ism@example.com"}),
            "phone": forms.TextInput(attrs={"placeholder": "+998 90 123 45 67"}),
            "location": forms.TextInput(attrs={"placeholder": "Toshkent, O'zbekiston"}),
            "github_url": forms.URLInput(
                attrs={"placeholder": "https://github.com/username"}
            ),
            "telegram_url": forms.URLInput(
                attrs={"placeholder": "https://t.me/username"}
            ),
            "linkedin_url": forms.URLInput(
                attrs={"placeholder": "https://linkedin.com/in/username"}
            ),
            "instagram_url": forms.URLInput(
                attrs={"placeholder": "https://instagram.com/username"}
            ),
        }


class SkillForm(StyledModelForm):
    wide_fields = ("name",)

    class Meta:
        model = Skill
        fields = ("name", "category", "level", "icon", "order")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Masalan: Django"}),
            "level": forms.NumberInput(attrs={"min": 0, "max": 100, "step": 5}),
            "icon": forms.TextInput(attrs={"placeholder": "bi-code-slash"}),
            "order": forms.NumberInput(attrs={"min": 0}),
        }


class ProjectForm(StyledModelForm):
    wide_fields = (
        "short_description",
        "description",
        "image",
        "technologies",
    )

    class Meta:
        model = Project
        fields = (
            "title",
            "short_description",
            "description",
            "image",
            "technologies",
            "project_url",
            "github_url",
            "featured",
            "order",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Loyiha nomi"}),
            "short_description": forms.Textarea(
                attrs={"rows": 2, "placeholder": "Loyiha haqida 1-2 gap."}
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 7,
                    "placeholder": "Vazifa, ishlatilgan yechim va natija haqida yozing.",
                }
            ),
            "image": forms.ClearableFileInput(
                attrs={
                    "accept": "image/*",
                    "data-image-input": "",
                    "data-preview": "#projectImagePreview",
                }
            ),
            "technologies": forms.TextInput(
                attrs={"placeholder": "Django, Bootstrap 5, SQLite"}
            ),
            "project_url": forms.URLInput(
                attrs={"placeholder": "https://loyiha.uz"}
            ),
            "github_url": forms.URLInput(
                attrs={"placeholder": "https://github.com/username/loyiha"}
            ),
            "order": forms.NumberInput(attrs={"min": 0}),
        }


class ContactForm(StyledModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "email", "subject", "message")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Ismingiz", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "email@example.com", "autocomplete": "email"}),
            "subject": forms.TextInput(attrs={"placeholder": "Mavzu"}),
            "message": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Loyihangiz yoki savolingiz haqida qisqacha yozing...",
                }
            ),
        }


class OwnerAuthenticationForm(AuthenticationForm):
    """Faqat sayt egasi (staff) tizimga kirishi mumkin."""

    error_messages = {
        "invalid_login": "Foydalanuvchi nomi yoki parol noto'g'ri.",
        "inactive": "Bu hisob faol emas.",
        "not_owner": "Bu bo'lim faqat sayt egasi uchun.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Foydalanuvchi nomi"
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Foydalanuvchi nomi", "autofocus": True}
        )
        self.fields["password"].label = "Parol"
        self.fields["password"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Parol"}
        )

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError(
                self.error_messages["not_owner"], code="not_owner"
            )
