import logging
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.views import redirect_to_login
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMessage, mailers
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import ContactForm, OwnerAuthenticationForm, ProfileForm, ProjectForm, SkillForm
from .models import ContactMessage, Profile, Project, Skill

logger = logging.getLogger(__name__)

CONTACT_SUCCESS_MESSAGE = "Xabaringiz muvaffaqiyatli yuborildi. Tez orada javob beraman."


def client_ip(request):
    """So'rov yuboruvchining IP manzili (cheklovlar shu bo'yicha hisoblanadi)."""
    return request.META.get("REMOTE_ADDR") or "unknown"


def contact_rate_allowed(request):
    """Bir IP uchun aloqa xabarlariga cheklov qo'yadi (spambot himoyasi)."""
    key = f"contact-rate:{client_ip(request)}"
    count = cache.get(key, 0)
    if count >= settings.CONTACT_RATE_LIMIT:
        return False
    if count == 0:
        cache.set(key, 1, settings.CONTACT_RATE_WINDOW)
    else:
        try:
            cache.incr(key)
        except ValueError:
            # Kesh ayni paytda o'chirilgan bo'lsa — cheklovni e'tiborsiz qoldiramiz.
            cache.set(key, 1, settings.CONTACT_RATE_WINDOW)
    return True


def notify_owner(contact_message):
    """CONTACT_NOTIFY_EMAIL sozlangan bo'lsa — egasiga email xabarnoma yuboradi."""
    if not settings.CONTACT_NOTIFY_EMAIL:
        return
    try:
        email = EmailMessage(
            subject=f"[Portfolio] Yangi xabar: {contact_message.subject}",
            body=(
                f"Ism: {contact_message.name}\n"
                f"Email: {contact_message.email}\n"
                f"Vaqt: {contact_message.created_at:%d.%m.%Y %H:%M}\n\n"
                f"{contact_message.message}"
            ),
            to=[settings.CONTACT_NOTIFY_EMAIL],
        )
        mailers["default"].send_messages([email])
    except Exception:
        # Xabarnoma yuborilmay sayt ishlashda davom etadi.
        logger.exception("Aloqa xabari yuborib bo'lmadi.")


def owner_required(view_func):
    """Faqat sayt egasi (staff) uchun ruxsat beradi."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), settings.LOGIN_URL)
        if not request.user.is_staff:
            raise PermissionDenied("Bu bo'lim faqat sayt egasi uchun.")
        return view_func(request, *args, **kwargs)

    return wrapper


class OwnerLoginView(auth_views.LoginView):
    template_name = "registration/login.html"
    authentication_form = OwnerAuthenticationForm

    def throttle_key(self, request):
        return f"login-rate:{client_ip(request)}"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect("dashboard")

        # Brute-force himoyasi: juda ko'p muvaffaqiyatsiz urinishda bloklanadi.
        if request.method == "POST" and cache.get(self.throttle_key(request), 0) >= settings.LOGIN_RATE_LIMIT:
            messages.error(
                request,
                "Juda ko'p noto'g'ri urinish bo'ldi. Birozdan so'ng qayta urinib ko'ring.",
            )
            return self.render_to_response(self.get_context_data(form=self.get_form()))

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        cache.delete(self.throttle_key(self.request))
        return super().form_valid(form)

    def form_invalid(self, form):
        key = self.throttle_key(self.request)
        cache.add(key, 0, settings.LOGIN_RATE_WINDOW)
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, 1, settings.LOGIN_RATE_WINDOW)
        return super().form_invalid(form)


# ---------------------------------------------------------------------------
# Ommaviy sahifa
# ---------------------------------------------------------------------------


def home(request):
    contact_form = ContactForm(request.POST or None)
    scroll_to_contact = False

    if request.method == "POST":
        if contact_form.is_valid():
            if contact_form.cleaned_data.get("website"):
                # Honeypot to'ldirildi: ehtimol bot. Xatolik ko'rsatmaymiz,
                # lekin xabarni saqlamaymiz — bot farqni sezmaydi.
                logger.info("Aloqa formasida honeypot to'ldirildi (IP: %s)", client_ip(request))
                messages.success(request, CONTACT_SUCCESS_MESSAGE)
                return redirect(reverse("home") + "#contact")
            if not contact_rate_allowed(request):
                scroll_to_contact = True
                messages.error(
                    request,
                    "Juda ko'p xabar yuborildi. Birozdan so'ng qayta urinib ko'ring.",
                )
            else:
                contact_message = contact_form.save()
                notify_owner(contact_message)
                messages.success(request, CONTACT_SUCCESS_MESSAGE)
                return redirect(reverse("home") + "#contact")
        else:
            scroll_to_contact = True
            messages.error(
                request,
                "Xabarni yuborishda xatolik bor. Maydonlarni tekshirib, qayta yuboring.",
            )

    profile = Profile.load()
    # Context processor takroriy so'rov qilmasin deb shu yerga qo'yiladi.
    request._site_profile = profile
    skills = list(Skill.objects.all())
    skill_groups = []
    for value, label in Skill.Category.choices:
        items = [skill for skill in skills if skill.category == value]
        if items:
            skill_groups.append(
                {
                    "label": label,
                    "icon": Skill.CATEGORY_ICONS.get(value, "bi-stars"),
                    "skills": items,
                }
            )

    projects = list(Project.objects.all())

    context = {
        "profile": profile,
        "skills": skills,
        "skill_groups": skill_groups,
        "skill_count": len(skills),
        "projects": projects,
        "project_count": len(projects),
        "skill_group_count": len(skill_groups),
        "contact_form": contact_form,
        "scroll_to_contact": scroll_to_contact,
    }
    return render(request, "portfolio/home.html", context)


# ---------------------------------------------------------------------------
# Boshqaruv paneli (faqat egasi)
# ---------------------------------------------------------------------------


def paginate(request, queryset, per_page):
    """Ro'yxatni sahifalaydi: ?page=2. Noto'g'ri qiymat 1-sahifaga tushadi."""
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


@owner_required
def dashboard(request):
    context = {
        "profile": Profile.load(),
        "project_count": Project.objects.count(),
        "skill_count": Skill.objects.count(),
        "message_count": ContactMessage.objects.count(),
        "unread_count": ContactMessage.objects.filter(is_read=False).count(),
        "recent_messages": ContactMessage.objects.all()[:3],
        "recent_projects": Project.objects.all()[:4],
        "recent_skills": Skill.objects.all()[:6],
    }
    return render(request, "portfolio/dashboard/index.html", context)


@owner_required
def profile_edit(request):
    profile = Profile.load()
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profil ma'lumotlari saqlandi.")
        return redirect("dashboard")

    return render(
        request,
        "portfolio/dashboard/profile_form.html",
        {"form": form, "profile": profile},
    )


@owner_required
def skill_list(request):
    page_obj = paginate(request, Skill.objects.all(), 20)
    return render(
        request,
        "portfolio/dashboard/skill_list.html",
        {"skills": page_obj, "page_obj": page_obj},
    )


@owner_required
def skill_create(request):
    form = SkillForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Yangi ko'nikma qo'shildi.")
        return redirect("skill_list")
    return render(
        request,
        "portfolio/dashboard/skill_form.html",
        {"form": form, "title": "Yangi ko'nikma", "submit_label": "Qo'shish"},
    )


@owner_required
def skill_edit(request, pk):
    skill = get_object_or_404(Skill, pk=pk)
    form = SkillForm(request.POST or None, instance=skill)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ko'nikma yangilandi.")
        return redirect("skill_list")
    return render(
        request,
        "portfolio/dashboard/skill_form.html",
        {"form": form, "skill": skill, "title": "Ko'nikmani tahrirlash", "submit_label": "Saqlash"},
    )


@owner_required
@require_POST
def skill_delete(request, pk):
    skill = get_object_or_404(Skill, pk=pk)
    name = skill.name
    skill.delete()
    messages.success(request, f"'{name}' ko'nikmasi o'chirildi.")
    return redirect("skill_list")


@owner_required
def project_list(request):
    page_obj = paginate(request, Project.objects.all(), 12)
    return render(
        request,
        "portfolio/dashboard/project_list.html",
        {"projects": page_obj, "page_obj": page_obj},
    )


@owner_required
def project_create(request):
    form = ProjectForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        project = form.save()
        messages.success(request, f"'{project.title}' ishi qo'shildi.")
        return redirect("project_list")
    return render(
        request,
        "portfolio/dashboard/project_form.html",
        {"form": form, "title": "Yangi ish qo'shish", "submit_label": "Qo'shish"},
    )


@owner_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    form = ProjectForm(request.POST or None, request.FILES or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"'{project.title}' ishi yangilandi.")
        return redirect("project_list")
    return render(
        request,
        "portfolio/dashboard/project_form.html",
        {
            "form": form,
            "project": project,
            "title": "Ishni tahrirlash",
            "submit_label": "Saqlash",
        },
    )


@owner_required
@require_POST
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    title = project.title
    if project.image:
        project.image.delete(save=False)
    project.delete()
    messages.success(request, f"'{title}' ishi o'chirildi.")
    return redirect("project_list")


@owner_required
def message_list(request):
    page_obj = paginate(request, ContactMessage.objects.all(), 12)
    context = {
        "messages_list": page_obj,
        "page_obj": page_obj,
        "unread_count": ContactMessage.objects.filter(is_read=False).count(),
    }
    return render(request, "portfolio/dashboard/message_list.html", context)


@owner_required
@require_POST
def message_toggle(request, pk):
    contact_message = get_object_or_404(ContactMessage, pk=pk)
    contact_message.is_read = not contact_message.is_read
    contact_message.save(update_fields=["is_read"])
    if contact_message.is_read:
        messages.success(request, "Xabar o'qilgan deb belgilandi.")
    else:
        messages.success(request, "Xabar o'qilmagan deb belgilandi.")
    return redirect("message_list")


@owner_required
@require_POST
def message_delete(request, pk):
    contact_message = get_object_or_404(ContactMessage, pk=pk)
    contact_message.delete()
    messages.success(request, "Xabar o'chirildi.")
    return redirect("message_list")


# ---------------------------------------------------------------------------
# SEO: robots.txt va sitemap.xml
# ---------------------------------------------------------------------------


def robots_txt(request):
    """Qidiruv botlari uchun ko'rsatma (panel va kirish sahifalari yashirin)."""
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /kirish/",
        "Disallow: /boshqaruv/",
        "",
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap_xml'))}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def sitemap_xml(request):
    """Sayt sahifalari ro'yxati (qidiruv tizimlari uchun)."""
    profile = Profile.objects.filter(pk=1).first()
    return render(
        request,
        "portfolio/sitemap.xml",
        {
            "site_url": request.build_absolute_uri(reverse("home")),
            "lastmod": profile.updated_at if profile else None,
        },
        content_type="application/xml",
    )
