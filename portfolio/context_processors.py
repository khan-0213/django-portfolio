from .models import ContactMessage, Profile


def site_context(request):
    """Profil va (egasi uchun) o'qilmagan xabarlar sonini shablonlarga beradi."""
    # View allaqachon profilni olsa — takroriy so'rov qilmaymiz.
    profile = getattr(request, "_site_profile", None)
    if profile is None:
        profile = Profile.objects.filter(pk=1).first()
        request._site_profile = profile
    unread_count = 0
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and user.is_staff:
        unread_count = ContactMessage.objects.filter(is_read=False).count()
    return {
        "site_profile": profile,
        "unread_messages": unread_count,
    }
