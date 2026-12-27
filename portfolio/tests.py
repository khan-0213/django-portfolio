import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import ContactMessage, Profile, Project, Skill

User = get_user_model()


def make_image(name="rasm.png", size=(40, 50)):
    buffer = BytesIO()
    Image.new("RGB", size, "#6366f1").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class PublicPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        profile = Profile.load()
        profile.full_name = "Aziz Karimov"
        profile.role = "Django dasturchi"
        profile.tagline = "Ishonchli veb-ilovalar yarataman."
        profile.about = "Men haqimda matni."
        profile.location = "Toshkent"
        profile.save()

        Skill.objects.create(name="Django", category="backend", level=85)
        Project.objects.create(
            title="Birinchi loyiha",
            short_description="Loyiha haqida qisqa gap.",
            description="Loyihaning to'liq tavsifi.",
            technologies="Django, Bootstrap 5",
            featured=True,
        )

    def test_home_page_shows_profile_skills_and_projects(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aziz Karimov")
        self.assertContains(response, "Django dasturchi")
        self.assertContains(response, "Ishonchli veb-ilovalar yarataman.")
        self.assertContains(response, "Men haqimda matni.")
        self.assertContains(response, "Django")
        self.assertContains(response, "Birinchi loyiha")
        self.assertContains(response, "85%")
        self.assertContains(response, "avatar-placeholder.svg")
        self.assertContains(response, "project-placeholder.svg")

    def test_contact_form_saves_message(self):
        response = self.client.post(
            reverse("home"),
            {
                "name": "Mijoz",
                "email": "mijoz@example.com",
                "subject": "Yangi loyiha",
                "message": "Salom, loyiha haqida gaplashmoqchi edim.",
            },
        )
        self.assertRedirects(
            response,
            reverse("home") + "#contact",
            fetch_redirect_response=False,
        )
        message = ContactMessage.objects.get()
        self.assertEqual(message.name, "Mijoz")
        self.assertEqual(message.email, "mijoz@example.com")
        self.assertFalse(message.is_read)

    def test_invalid_contact_form_does_not_save(self):
        response = self.client.post(reverse("home"), {"name": "", "message": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertTrue(response.context["scroll_to_contact"])
        self.assertIn("name", response.context["contact_form"].errors)
        self.assertIn("email", response.context["contact_form"].errors)

    def test_login_page_is_available(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Faqat sayt egasi uchun")


class OwnerAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            username="egasi",
            password="KuchliParol123!",
            is_staff=True,
            is_superuser=True,
        )
        cls.visitor = User.objects.create_user(
            username="mehmon",
            password="MehmonParol123!",
        )

        profile = Profile.load()
        profile.full_name = "Eski ism"
        profile.save()

        cls.skill = Skill.objects.create(name="Python", category="backend", level=80)
        cls.project = Project.objects.create(
            title="Eski loyiha",
            short_description="Qisqa tavsif.",
            description="To'liq tavsif.",
        )
        cls.message = ContactMessage.objects.create(
            name="Mijoz",
            email="mijoz@example.com",
            subject="Savol",
            message="Xabar matni.",
        )

    # ---------- Ruxsatlar ----------

    def test_anonymous_user_is_redirected_to_login(self):
        urls = [
            reverse("dashboard"),
            reverse("profile_edit"),
            reverse("skill_list"),
            reverse("skill_create"),
            reverse("project_list"),
            reverse("project_create"),
            reverse("message_list"),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("login")))

    def test_regular_user_gets_forbidden(self):
        self.client.force_login(self.visitor)
        urls = [
            reverse("dashboard"),
            reverse("profile_edit"),
            reverse("skill_list"),
            reverse("skill_create"),
            reverse("skill_edit", args=[self.skill.pk]),
            reverse("project_list"),
            reverse("project_create"),
            reverse("project_edit", args=[self.project.pk]),
            reverse("message_list"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_regular_user_cannot_change_or_delete_data(self):
        self.client.force_login(self.visitor)

        response = self.client.post(
            reverse("skill_delete", args=[self.skill.pk])
        )
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Skill.objects.filter(pk=self.skill.pk).exists())

        response = self.client.post(
            reverse("project_delete", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

        response = self.client.post(
            reverse("message_toggle", args=[self.message.pk])
        )
        self.assertEqual(response.status_code, 403)
        self.message.refresh_from_db()
        self.assertFalse(self.message.is_read)

    def test_non_staff_user_cannot_log_in(self):
        response = self.client.post(
            reverse("login"),
            {"username": "mehmon", "password": "MehmonParol123!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "faqat sayt egasi uchun")

    def test_owner_can_log_in_and_open_dashboard(self):
        response = self.client.post(
            reverse("login"),
            {"username": "egasi", "password": "KuchliParol123!"},
            follow=True,
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Umumiy ko'rinish")

        for url in [
            reverse("dashboard"),
            reverse("profile_edit"),
            reverse("skill_list"),
            reverse("skill_create"),
            reverse("skill_edit", args=[self.skill.pk]),
            reverse("project_list"),
            reverse("project_create"),
            reverse("project_edit", args=[self.project.pk]),
            reverse("message_list"),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    # ---------- Profil ----------

    def test_owner_can_update_profile_with_photo(self):
        self.client.force_login(self.owner)

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse("profile_edit"),
                    {
                        "full_name": "Aziz Karimov",
                        "role": "Django dasturchi",
                        "tagline": "Yangi shior.",
                        "about": "Yangi men haqimda matni.",
                        "email": "aziz@example.com",
                        "phone": "+998 90 123 45 67",
                        "location": "Toshkent, O'zbekiston",
                        "github_url": "https://github.com/aziz",
                        "telegram_url": "",
                        "linkedin_url": "",
                        "instagram_url": "",
                        "photo": make_image(),
                    },
                    follow=True,
                )

        self.assertRedirects(response, reverse("dashboard"))
        profile = Profile.load()
        self.assertEqual(profile.full_name, "Aziz Karimov")
        self.assertEqual(profile.email, "aziz@example.com")
        self.assertTrue(profile.photo.name.startswith("profile/"))
        self.assertContains(response, "Profil ma&#x27;lumotlari saqlandi.")

    def test_owner_can_remove_profile_photo(self):
        self.client.force_login(self.owner)

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                self.client.post(
                    reverse("profile_edit"),
                    {"full_name": "Aziz", "photo": make_image()},
                )
                profile = Profile.load()
                self.assertTrue(profile.photo)

                response = self.client.post(
                    reverse("profile_edit"),
                    {"full_name": "Aziz", "photo-clear": "on"},
                )
                self.assertRedirects(response, reverse("dashboard"))
                profile.refresh_from_db()
                self.assertFalse(profile.photo)

    # ---------- Ko'nikmalar ----------

    def test_owner_can_create_edit_and_delete_skill(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("skill_create"),
            {
                "name": "Bootstrap 5",
                "category": "frontend",
                "level": 75,
                "icon": "bi-bootstrap",
                "order": 2,
            },
        )
        self.assertRedirects(response, reverse("skill_list"))
        new_skill = Skill.objects.get(name="Bootstrap 5")
        self.assertEqual(new_skill.category, "frontend")
        self.assertEqual(new_skill.level, 75)

        response = self.client.post(
            reverse("skill_edit", args=[new_skill.pk]),
            {
                "name": "Bootstrap 5.3",
                "category": "frontend",
                "level": 90,
                "icon": "bi-bootstrap",
                "order": 1,
            },
        )
        self.assertRedirects(response, reverse("skill_list"))
        new_skill.refresh_from_db()
        self.assertEqual(new_skill.name, "Bootstrap 5.3")
        self.assertEqual(new_skill.level, 90)

        response = self.client.post(reverse("skill_delete", args=[new_skill.pk]))
        self.assertRedirects(response, reverse("skill_list"))
        self.assertFalse(Skill.objects.filter(pk=new_skill.pk).exists())

    def test_skill_level_out_of_range_is_rejected(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("skill_create"),
            {
                "name": "Xato ko'nikma",
                "category": "backend",
                "level": 150,
                "icon": "bi-code-slash",
                "order": 0,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("level", response.context["form"].errors)
        self.assertFalse(Skill.objects.filter(name="Xato ko'nikma").exists())

    def test_delete_views_require_post(self):
        self.client.force_login(self.owner)
        for url in [
            reverse("skill_delete", args=[self.skill.pk]),
            reverse("project_delete", args=[self.project.pk]),
            reverse("message_delete", args=[self.message.pk]),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.assertTrue(Skill.objects.filter(pk=self.skill.pk).exists())
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())
        self.assertTrue(ContactMessage.objects.filter(pk=self.message.pk).exists())

    # ---------- Ishlar ----------

    def test_owner_can_create_edit_and_delete_project(self):
        self.client.force_login(self.owner)

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse("project_create"),
                    {
                        "title": "Yangi loyiha",
                        "short_description": "Qisqa tavsif.",
                        "description": "To'liq tavsif.",
                        "image": make_image("loyiha.png", (160, 100)),
                        "technologies": "Django, Bootstrap 5",
                        "project_url": "https://example.com",
                        "github_url": "https://github.com/egasi/loyiha",
                        "featured": "on",
                        "order": 3,
                    },
                )
                self.assertRedirects(response, reverse("project_list"))
                project = Project.objects.get(title="Yangi loyiha")
                self.assertEqual(project.slug, "yangi-loyiha")
                self.assertTrue(project.featured)
                self.assertTrue(project.image.name.startswith("projects/"))
                self.assertEqual(
                    project.technology_list, ["Django", "Bootstrap 5"]
                )

                response = self.client.post(
                    reverse("project_edit", args=[project.pk]),
                    {
                        "title": "Yangi loyiha 2",
                        "short_description": "Yangilangan tavsif.",
                        "description": "Yangilangan to'liq tavsif.",
                        "technologies": "Django",
                        "project_url": "",
                        "github_url": "",
                        "order": 1,
                    },
                )
                self.assertRedirects(response, reverse("project_list"))
                project.refresh_from_db()
                self.assertEqual(project.title, "Yangi loyiha 2")
                self.assertFalse(project.featured)
                self.assertEqual(project.slug, "yangi-loyiha")

                response = self.client.post(reverse("project_delete", args=[project.pk]))
                self.assertRedirects(response, reverse("project_list"))
                self.assertFalse(Project.objects.filter(pk=project.pk).exists())

    def test_project_slug_stays_unique(self):
        first = Project.objects.create(
            title="Bir xil nom",
            short_description="Birinchi.",
            description="Tavsif.",
        )
        second = Project.objects.create(
            title="Bir xil nom",
            short_description="Ikkinchi.",
            description="Tavsif.",
        )
        self.assertNotEqual(first.slug, second.slug)
        self.assertTrue(second.slug.startswith("bir-xil-nom-"))

    # ---------- Xabarlar ----------

    def test_owner_can_toggle_and_delete_message(self):
        self.client.force_login(self.owner)

        response = self.client.post(reverse("message_toggle", args=[self.message.pk]))
        self.assertRedirects(response, reverse("message_list"))
        self.message.refresh_from_db()
        self.assertTrue(self.message.is_read)

        self.client.post(reverse("message_toggle", args=[self.message.pk]))
        self.message.refresh_from_db()
        self.assertFalse(self.message.is_read)

        response = self.client.post(reverse("message_delete", args=[self.message.pk]))
        self.assertRedirects(response, reverse("message_list"))
        self.assertFalse(ContactMessage.objects.filter(pk=self.message.pk).exists())

    def test_owner_can_log_out(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)
