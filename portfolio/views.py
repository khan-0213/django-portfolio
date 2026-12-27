from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import ContactForm, OwnerAuthenticationForm, ProfileForm, ProjectForm, SkillForm
from .models import ContactMessage, Profile, Project, Skill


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

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect("dashboard")
        return super().dispatch(request, *args, **kwargs)


# ---------------------------------------------------------------------------
# Ommaviy sahifa
# ---------------------------------------------------------------------------


def home(request):
    contact_form = ContactForm(request.POST or None)
    scroll_to_contact = False

    if request.method == "POST":
        if contact_form.is_valid():
            contact_form.save()
            messages.success(
                request,
                "Xabaringiz muvaffaqiyatli yuborildi. Tez orada javob beraman.",
            )
            return redirect(reverse("home") + "#contact")
        scroll_to_contact = True
        messages.error(
            request,
            "Xabarni yuborishda xatolik bor. Maydonlarni tekshirib, qayta yuboring.",
        )

    profile = Profile.load()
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
    return render(
        request,
        "portfolio/dashboard/skill_list.html",
        {"skills": Skill.objects.all()},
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
    return render(
        request,
        "portfolio/dashboard/project_list.html",
        {"projects": Project.objects.all()},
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
    context = {
        "messages_list": ContactMessage.objects.all(),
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
