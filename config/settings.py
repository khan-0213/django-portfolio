"""
Django settings for the portfolio project.
"""

import os
import sys
from pathlib import Path

import dj_database_url
from django.contrib.messages import constants as message_constants

BASE_DIR = Path(__file__).resolve().parent.parent

# `manage.py test` ishga tushirilgani aniqlanadi (deploy sozlamalari testlarga
# xalaqit bermasin, masalan SECURE_SSL_REDIRECT).
IS_TESTING = "test" in sys.argv


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in {"1", "true", "yes", "on"}


def env_int(name, default):
    """Muhit o'zgaruvchisini butun songa o'giradi (xato bo'lsa default)."""
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-portfolio-dev-key-change-me-in-production-7x9k2m",
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env_bool("DJANGO_DEBUG", True)

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost,zbek.uz,www.zbek.uz"
    ).split(",")
    if host.strip()
]

# Render.com avtomatik beradigan domen (masalan: myapp.onrender.com)
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# HTTPS orqali (masalan, Nginx yoki Render ortida) forma yuborish uchun ishonchli domenlar.
# Misol: DJANGO_CSRF_TRUSTED_ORIGINS=https://domeningiz.uz,https://www.domeningiz.uz
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
for host in ALLOWED_HOSTS:
    if host not in {"127.0.0.1", "localhost", "*"}:
        https_origin = f"https://{host}"
        if https_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(https_origin)


# ---------------------------------------------------------------------------
# Ishlab chiqish (production) xavfsizlik sozlamalari
# DEBUG=True (ishlab chiqish) da bu sozlamalar o'chiriladi.
# ---------------------------------------------------------------------------

if not DEBUG and not IS_TESTING:
    # Barcha so'rovlar HTTPS ga yo'naltirilsin (reverse proxy ortida ishlasa
    # DJANGO_TRUST_PROXY=1 qiling).
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = env_int("DJANGO_HSTS_SECONDS", 31536000)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    if env_bool("DJANGO_TRUST_PROXY", True):
        # Nginx kabi reverse proxy orqali ishlaganda.
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Loyiha ilovasi
    "portfolio.apps.PortfolioConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "portfolio.context_processors.site_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Database (DATABASE_URL berilsa PostgreSQL, bo'lmasa SQLite ishlatiladi)

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
if DATABASE_URL and not IS_TESTING:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            ssl_require=env_bool("DJANGO_DB_SSL", True),
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# Kesh: cheklov hisoblagichi (login, aloqa formasi) uchun ishlatiladi.
# Ishlab chiqishda Redis kabi kuchliroq keshga o'tkazsa bo'ladi.

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "portfolio-cache",
    }
}


# Cheklovlar: spambot va brute-force himoyasi

LOGIN_RATE_LIMIT = env_int("DJANGO_LOGIN_RATE_LIMIT", 8)  # muvaffaqiyatsiz urinish
LOGIN_RATE_WINDOW = env_int("DJANGO_LOGIN_RATE_WINDOW", 300)  # soniya

CONTACT_RATE_LIMIT = env_int("CONTACT_RATE_LIMIT", 10)  # xabar (soatiga, bir IP)
CONTACT_RATE_WINDOW = env_int("CONTACT_RATE_WINDOW", 3600)  # soniya

# Yuklanadigan rasmning maksimal hajmi (bayt)
MAX_UPLOAD_IMAGE_SIZE = env_int("DJANGO_MAX_IMAGE_SIZE", 5 * 1024 * 1024)


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True


# Static and media files

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
SERVE_MEDIA = env_bool("DJANGO_SERVE_MEDIA", True)


# Authentication (faqat egasi uchun)

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "home"


# Messages: Django xatolik yorlig'ini Bootstrap "danger" klassiga moslash

MESSAGE_TAGS = {
    message_constants.ERROR: "danger",
}


# Email (Django 6.1 MAILERS API). Sozlamalar EMAIL_* muhit o'zgaruvchilaridan
# o'qiladi. Aloqa formasidan kelgan xabar egasiga email xabarnoma yuborish uchun
# CONTACT_NOTIFY_EMAIL ni to'ldiring (bo'sh qolsa — xabar faqat panelga saqlanadi).

CONTACT_NOTIFY_EMAIL = os.environ.get("CONTACT_NOTIFY_EMAIL", "").strip()

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": os.environ.get("EMAIL_HOST", "localhost"),
            "port": env_int("EMAIL_PORT", 587),
            "username": os.environ.get("EMAIL_USERNAME", ""),
            "password": os.environ.get("EMAIL_PASSWORD", ""),
            "use_tls": env_bool("EMAIL_USE_TLS", True),
            "timeout": env_int("EMAIL_TIMEOUT", 10),
        },
    },
}

DEFAULT_FROM_EMAIL = os.environ.get("EMAIL_FROM", "portfolio@localhost")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
