# Portfolio — Django + Bootstrap 5

Shaxsiy portfolio sayti: rasm, "Men haqimda", ko'nikmalar, bajargan ishlar va aloqa formasi.
Sayt mazmunini faqat egasi boshqaradi. Ro'yxatdan o'tish yo'q.

## Imkoniyatlar

- Bir sahifali zamonaviy dizayn: hero (rasm bilan), men haqimda, ko'nikmalar, ishlar, aloqa.
- **Profil:** rasm, ism, kasb, shior, "men haqimda" matni, email, telefon, joylashuv, GitHub, Telegram, LinkedIn, Instagram.
- **Ko'nikmalar:** nom, yo'nalish, daraja (0–100), ikonka va tartib. Saytda progress ko'rinishida chiqadi.
- **Ishlar:** rasm, qisqa va to'liq tavsif, texnologiyalar, jonli havola, GitHub havolasi, "Tanlangan" belgisi, tartib. Saytda karta va "Batafsil" oynasi chiqadi.
- **Aloqa formasi:** xabarlar bazaga saqlanadi. Panelda o'qish, o'qilgan deb belgilash va o'chirish mumkin.
- **Boshqaruv paneli:** `/boshqaruv/` — faqat egasi (staff/superuser) uchun. Django admin ham mavjud: `/admin/`.
- **Ruxsatlar:** anonim foydalanuvchi kirish sahifasiga yo'naltiriladi, oddiy (staff bo'lmagan) foydalanuvchi 403 oladi.
- Mobil qurilmalarga moslashgan. Bootstrap 5, Bootstrap Icons va Plus Jakarta Sans shrifti CDN orqali ulanadi.

## Tez ishga tushirish

Loyiha papkasida `venv` va `db.sqlite3` allaqachon tayyor. Birinchi marta o'z hisobingizni yaratib, serverni ishga tushiring:

```bash
cd "/home/zavqiddin/Django Loyhalar/portfolio"
source venv/bin/activate
python manage.py createsuperuser
python manage.py runserver
```

Keyin brauzerda oching:

| Sahifa | Manzil |
| --- | --- |
| Sayt | http://127.0.0.1:8000/ |
| Egasi uchun kirish | http://127.0.0.1:8000/kirish/ |
| Boshqaruv paneli | http://127.0.0.1:8000/boshqaruv/ |
| Django admin | http://127.0.0.1:8000/admin/ |

`createsuperuser` so'raydigan foydalanuvchi nomi, email va parolni eslab qoling. Faqat shu hisob bilan tahrirlash mumkin. Parolni keyin o'zgartirish:

```bash
python manage.py changepassword <foydalanuvchi_nomi>
```

### Toza muhitda o'rnatish

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo        # ixtiyoriy: namunaviy ma'lumotlar
python manage.py runserver
```

## Rasmingizni va ma'lumotlaringizni qanday kiritasiz

1. `/kirish/` orqali o'z hisobingiz bilan kiring.
2. **Profil** bo'limiga o'ting.
3. Rasmni tanlang, ism, kasb, matn va aloqa ma'lumotlarini to'ldiring.
4. **O'zgarishlarni saqlash** tugmasini bosing.

Tayyor rasm loyihaga qo'shilmagan. Rasm yuklanmaguncha saytda chiroyli joy egasi (placeholder) ko'rinadi.
Vertikal (4:5) portret rasm eng yaxshi chiqadi. Rasm yuklash uchun `Pillow` o'rnatilgan.

Qolgan bo'limlar:

- **Ko'nikmalar** → `Yangi ko'nikma`. Har bir ko'nikma uchun yo'nalish, daraja va Bootstrap Icons ikonkasini tanlang.
- **Ishlarim** → `Yangi ish`. Rasm, qisqa tavsif, to'liq tavsif, texnologiyalar (vergul bilan) va havolalarni kiriting.
- **Xabarlar** → aloqa formasi orqali kelgan xabarlar. O'qilgan deb belgilash yoki o'chirish mumkin.

## Namunaviy ma'lumotlar haqida

`db.sqlite3` ichida sayt dizayni ko'rinishi uchun namunaviy ma'lumotlar bor: "Ism Familiya", 8 ta ko'nikma va 3 ta ish.
**Bular haqiqiy ma'lumot emas.** Panel orqali o'zingiznikiga almashtiring yoki o'chiring.

Namunaviy holatga qaytarish kerak bo'lsa:

```bash
python manage.py seed_demo --reset
```

Diqqat: `--reset` barcha ko'nikmalar, ishlar va xabarlarni o'chiradi hamda profil matnini namunaviy holatga qaytaradi.
Yuklangan rasm saqlanib qoladi. Bu buyruqni haqiqiy ma'lumotlar kiritilgandan keyin ishlatmang.

## Sozlamalar

Asosiy sozlamalar `config/settings.py` da:

- `LANGUAGE_CODE = "uz"`, `TIME_ZONE = "Asia/Tashkent"`.
- `LOGIN_URL = "login"`, `LOGIN_REDIRECT_URL = "dashboard"`, `LOGOUT_REDIRECT_URL = "home"`.
- Rasm va fayllar: `media/profile/`, `media/projects/`.
- Muhit o'zgaruvchilari: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`.

Ishlab chiqishda `DEBUG=True`. Internetga chiqarishdan oldin:

1. `DJANGO_DEBUG=False` qiling.
2. Yangi `DJANGO_SECRET_KEY` o'rnating.
3. `DJANGO_ALLOWED_HOSTS` ga domeningizni yozing.
4. `python manage.py collectstatic` va `python manage.py migrate` ni bajaring.
5. `media/` va `staticfiles/` papkalarini veb-server orqali uzating.
6. HTTPS dan foydalaning.

Eslatma: aloqa formasi xabarlari emailga yuborilmaydi, ular panelda saqlanadi.

## Loyiha tuzilishi

```text
portfolio/
├── config/                 # Django sozlamalari va asosiy URL'lar
├── media/                  # Yuklangan rasmlar (profile/, projects/)
├── portfolio/              # Asosiy ilova
│   ├── management/commands/seed_demo.py
│   ├── migrations/
│   ├── static/portfolio/   # CSS, JS, SVG placeholder'lar
│   ├── templates/          # Ommaviy sahifa, panel, login
│   ├── admin.py
│   ├── context_processors.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── manage.py
├── requirements.txt
└── README.md
```

## Testlar

```bash
python manage.py test portfolio
```

Testlar ommaviy sahifa, aloqa formasi, ruxsatlar (anonim, oddiy foydalanuvchi, egasi), profil/rasm, ko'nikma va ish CRUD amallari hamda xabarlarni tekshiradi.
