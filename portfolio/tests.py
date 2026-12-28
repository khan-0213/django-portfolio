import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.storage import default_storage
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

    def test_project_modal_shows_project_link(self):
        """Batafsil oynasida loyiha havolasi bo'ladi va u to'g'ridan-to'g'ri ochadi."""
        project = Project.objects.get(title="Birinchi loyiha")
        project.project_url = "https://example.com/loyiha"
        project.github_url = "https://github.com/aziz/loyiha"
        project.save()

        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Loyiha havolasi")
        self.assertContains(response, 'href="https://example.com/loyiha"')
        self.assertContains(response, 'href="https://github.com/aziz/loyiha"')
        self.assertContains(response, "target=\"_blank\"")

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

    def test_footer_shows_subtle_login_link_for_anonymous_visitor(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("login")}"')
        self.assertNotContains(response, f'href="{reverse("dashboard")}"')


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


class ContactSpamProtectionTests(TestCase):
    """Aloqa formasi: honeypot va bir IP uchun cheklov."""

    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @staticmethod
    def valid_data(**extra):
        data = {
            "name": "Mijoz",
            "email": "mijoz@example.com",
            "subject": "Savol",
            "message": "Salom, loyiha haqida gaplashmoqchi edim.",
        }
        data.update(extra)
        return data

    def test_honeypot_field_is_rendered_but_hidden(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "contact-honeypot")

    @override_settings(CONTACT_RATE_LIMIT=3)
    def test_honeypot_message_is_not_saved(self):
        response = self.client.post(
            reverse("home"), self.valid_data(website="http://spam.example")
        )
        self.assertRedirects(
            response, reverse("home") + "#contact", fetch_redirect_response=False
        )
        self.assertEqual(ContactMessage.objects.count(), 0)

    @override_settings(CONTACT_RATE_LIMIT=3)
    def test_rate_limit_blocks_extra_messages(self):
        for index in range(3):
            self.client.post(reverse("home"), self.valid_data(subject=f"Savol {index}"))
        self.assertEqual(ContactMessage.objects.count(), 3)

        response = self.client.post(reverse("home"), self.valid_data(subject="Ortiqcha"))
        self.assertEqual(ContactMessage.objects.count(), 3)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["scroll_to_contact"])


class LoginThrottleTests(TestCase):
    """Kirish oynasida brute-force himoyasi."""

    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            username="egasi", password="KuchliParol123!", is_staff=True
        )

    def tearDown(self):
        cache.clear()

    @override_settings(LOGIN_RATE_LIMIT=3)
    def test_too_many_failed_attempts_blocks_login(self):
        for _ in range(3):
            response = self.client.post(
                reverse("login"), {"username": "egasi", "password": "notogri-parol"}
            )
            self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        # Cheklovdan keyin to'g'ri parol bilan ham kirib bo'lmaydi.
        response = self.client.post(
            reverse("login"), {"username": "egasi", "password": "KuchliParol123!"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        # Xabar shablonda HTML escape qilinadi: apostrof &#x27; bo'ladi.
        self.assertContains(response, "Juda ko&#x27;p noto&#x27;g&#x27;ri urinish")


class ImageSizeLimitTests(TestCase):
    """Yuklanadigan rasm hajmi MAX_UPLOAD_IMAGE_SIZE bilan cheklanadi."""

    def setUp(self):
        self.owner = User.objects.create_user(
            username="egasi", password="KuchliParol123!", is_staff=True, is_superuser=True
        )
        self.client.force_login(self.owner)

    @override_settings(MAX_UPLOAD_IMAGE_SIZE=10)
    def test_oversized_profile_photo_is_rejected(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse("profile_edit"),
                    {"full_name": "Aziz Karimov", "photo": make_image()},
                )

        self.assertEqual(response.status_code, 200)
        self.assertIn("photo", response.context["form"].errors)
        self.assertIn("MB", str(response.context["form"].errors["photo"]))
        self.assertFalse(Profile.load().photo)

    @override_settings(MAX_UPLOAD_IMAGE_SIZE=10)
    def test_oversized_project_image_is_rejected(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse("project_create"),
                    {
                        "title": "Katta rasm",
                        "short_description": "Qisqa tavsif.",
                        "description": "To'liq tavsif.",
                        "image": make_image("katta.png", (160, 100)),
                        "technologies": "Django",
                        "order": 0,
                    },
                )

        self.assertEqual(response.status_code, 200)
        self.assertIn("image", response.context["form"].errors)
        self.assertFalse(Project.objects.filter(title="Katta rasm").exists())


class OldFileCleanupTests(TestCase):
    """Rasm almashtirilganda eski fayl diskdan o'chiriladi."""

    def setUp(self):
        self.owner = User.objects.create_user(
            username="egasi", password="KuchliParol123!", is_staff=True, is_superuser=True
        )
        self.client.force_login(self.owner)

    def test_replacing_profile_photo_removes_old_file(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                self.client.post(
                    reverse("profile_edit"),
                    {"full_name": "Aziz", "photo": make_image("birinchi.png")},
                )
                profile = Profile.load()
                first_name = profile.photo.name
                self.assertTrue(first_name)

                self.client.post(
                    reverse("profile_edit"),
                    {"full_name": "Aziz", "photo": make_image("ikkinchi.png")},
                )
                profile.refresh_from_db()
                second_name = profile.photo.name

                self.assertNotEqual(first_name, second_name)
                self.assertFalse(default_storage.exists(first_name))
                self.assertTrue(default_storage.exists(second_name))

    def test_replacing_project_image_removes_old_file(self):
        data = {
            "title": "Rasmli loyiha",
            "short_description": "Qisqa tavsif.",
            "description": "To'liq tavsif.",
            "image": make_image("loyiha-birinchi.png", (160, 100)),
            "technologies": "Django",
            "order": 0,
        }
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                self.client.post(reverse("project_create"), data)
                project = Project.objects.get(title="Rasmli loyiha")
                first_name = project.image.name
                self.assertTrue(first_name)

                data["image"] = make_image("loyiha-ikkinchi.png", (160, 100))
                self.client.post(reverse("project_edit", args=[project.pk]), data)
                project.refresh_from_db()
                second_name = project.image.name

                self.assertNotEqual(first_name, second_name)
                self.assertFalse(default_storage.exists(first_name))
                self.assertTrue(default_storage.exists(second_name))


class PaginationTests(TestCase):
    """Panel ro'yxatlari sahifalangan."""

    def setUp(self):
        owner = User.objects.create_user(
            username="egasi", password="KuchliParol123!", is_staff=True, is_superuser=True
        )
        self.client.force_login(owner)
        for index in range(15):
            ContactMessage.objects.create(
                name=f"Mijoz {index}",
                email="mijoz@example.com",
                subject=f"Savol {index}",
                message="Xabar matni.",
            )

    def test_message_list_shows_twelve_per_page(self):
        response = self.client.get(reverse("message_list"))
        self.assertEqual(len(response.context["messages_list"]), 12)
        self.assertEqual(response.context["page_obj"].paginator.count, 15)
        self.assertContains(response, "1 / 2")

        response = self.client.get(reverse("message_list"), {"page": 2})
        self.assertEqual(len(response.context["messages_list"]), 3)
        self.assertEqual(response.context["page_obj"].number, 2)

    def test_invalid_page_number_falls_back_to_first_page(self):
        response = self.client.get(reverse("message_list"), {"page": "abc"})
        self.assertEqual(response.context["page_obj"].number, 1)
        self.assertEqual(response.status_code, 200)


class NotFoundAndSeoTests(TestCase):
    """404 sahifasi, robots.txt va sitemap.xml."""

    def test_custom_404_page_is_used(self):
        response = self.client.get("/yoq-sahifa/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Sahifa topilmadi", status_code=404)

    def test_robots_txt(self):
        response = self.client.get(reverse("robots_txt"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("User-agent: *", content)
        self.assertIn("Disallow: /boshqaruv/", content)
        self.assertIn("Sitemap:", content)

    def test_sitemap_xml(self):
        response = self.client.get(reverse("sitemap_xml"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("xml", response["Content-Type"])
        content = response.content.decode()
        self.assertIn("<urlset", content)
        self.assertIn(reverse("home"), content)
