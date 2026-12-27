from django.core.management.base import BaseCommand

from portfolio.models import ContactMessage, Profile, Project, Skill

DEMO_PROFILE = {
    "full_name": "Ism Familiya",
    "role": "Django dasturchi",
    "tagline": "Python va Django bilan tez, ishonchli va chiroyli veb-ilovalar yarataman.",
    "about": (
        "Salom! Men veb-ilovalar yaratishga qiziqadigan dasturchiman. Django va Bootstrap 5 "
        "yordamida g'oyani tushunarli, qulay va ishonchli mahsulotga aylantiraman.\n\n"
        "Bu matn namunaviy. Boshqaruv panelidagi \"Profil\" bo'limida o'zingiz haqingizdagi "
        "haqiqiy ma'lumotlarni yozing va rasmingizni yuklang."
    ),
    "email": "",
    "phone": "",
    "location": "O'zbekiston",
    "github_url": "",
    "telegram_url": "",
    "linkedin_url": "",
    "instagram_url": "",
}

DEMO_SKILLS = [
    {"name": "Python", "category": "backend", "level": 90, "icon": "bi-filetype-py", "order": 1},
    {"name": "Django", "category": "backend", "level": 85, "icon": "bi-code-slash", "order": 2},
    {"name": "REST API", "category": "backend", "level": 75, "icon": "bi-braces", "order": 3},
    {"name": "HTML / CSS", "category": "frontend", "level": 80, "icon": "bi-filetype-html", "order": 4},
    {"name": "Bootstrap 5", "category": "frontend", "level": 80, "icon": "bi-bootstrap", "order": 5},
    {"name": "JavaScript", "category": "frontend", "level": 65, "icon": "bi-filetype-js", "order": 6},
    {"name": "SQLite / PostgreSQL", "category": "database", "level": 75, "icon": "bi-database", "order": 7},
    {"name": "Git", "category": "tools", "level": 75, "icon": "bi-git", "order": 8},
]

DEMO_PROJECTS = [
    {
        "title": "Shaxsiy portfolio",
        "short_description": "Men haqimda, ko'nikmalar va ishlarni boshqarish uchun zamonaviy portfolio sayti.",
        "description": (
            "O'zimning tajribam va ishlarimni ko'rsatadigan bir sahifali portfolio sayti.\n\n"
            "Sayt orqali profil ma'lumotlari, ko'nikmalar va loyihalar faqat egasi tomonidan "
            "boshqariladi. Aloqa formasi orqali kelgan xabarlar boshqaruv panelida saqlanadi."
        ),
        "technologies": "Django, Bootstrap 5, SQLite, JavaScript",
        "featured": True,
        "order": 1,
    },
    {
        "title": "Vazifalar menejeri",
        "short_description": "Kundalik vazifalarni yaratish, belgilash va nazorat qilish uchun qulay veb-ilova.",
        "description": (
            "Foydalanuvchi yangi vazifa qo'shishi, muhimligini belgilashi va bajarilgan ishlarni "
            "kuzatishi mumkin.\n\n"
            "Loyihada Django ORM, formalar va Bootstrap 5 interfeysi ishlatilgan."
        ),
        "technologies": "Django, Bootstrap 5, JavaScript",
        "featured": False,
        "order": 2,
    },
    {
        "title": "Onlayn test platformasi",
        "short_description": "Testlar yaratish, topshirish va natijalarni ko'rish imkonini beruvchi platforma.",
        "description": (
            "O'qituvchilar test yaratadi, o'quvchilar esa uni onlayn topshiradi. Tizim javoblarni "
            "tekshiradi va natijani darhol ko'rsatadi.\n\n"
            "Bu loyiha foydalanuvchi rollari, test savollari va natijalar tarixini o'z ichiga oladi."
        ),
        "technologies": "Django, SQLite, Bootstrap 5",
        "featured": True,
        "order": 3,
    },
]


class Command(BaseCommand):
    help = "Saytni ko'rish uchun namunaviy (demo) ma'lumotlar qo'shadi."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Ko'nikma, ish va xabarlarni tozalab, namunaviy ma'lumotlarni qaytadan yozadi. Profil matni ham tiklanadi.",
        )

    def handle(self, *args, **options):
        reset = options["reset"]

        if reset:
            Skill.objects.all().delete()
            Project.objects.all().delete()
            ContactMessage.objects.all().delete()
            profile = Profile.load()
            for field, value in DEMO_PROFILE.items():
                setattr(profile, field, value)
            profile.save()
            self.stdout.write(self.style.WARNING("Eski ko'nikma, ish va xabarlar o'chirildi. Profil matni tiklandi."))
        else:
            profile, created = Profile.objects.get_or_create(pk=1, defaults=DEMO_PROFILE)
            if created:
                self.stdout.write(self.style.SUCCESS("Profil namunaviy ma'lumotlar bilan yaratildi."))
            else:
                self.stdout.write("Profil allaqachon mavjud — unga tegilmadi.")

        if not Skill.objects.exists():
            Skill.objects.bulk_create([Skill(**item) for item in DEMO_SKILLS])
            self.stdout.write(self.style.SUCCESS(f"{len(DEMO_SKILLS)} ta namunaviy ko'nikma qo'shildi."))
        else:
            self.stdout.write("Ko'nikmalar mavjud — yangilari qo'shilmadi.")

        if not Project.objects.exists():
            for item in DEMO_PROJECTS:
                Project.objects.create(**item)
            self.stdout.write(self.style.SUCCESS(f"{len(DEMO_PROJECTS)} ta namunaviy ish qo'shildi."))
        else:
            self.stdout.write("Ishlar mavjud — yangilari qo'shilmadi.")

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Tayyor. Endi boshqaruv panelida barcha ma'lumotlarni o'zingiznikiga almashtiring."))
