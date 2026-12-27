from .models import ContactMessage, Profile


def site_context(request):
    """Profil va (egasi uchun) o'qilmagan xabarlar sonini shablonlarga beradi."""
    profile = Profile.objects.filter(pk=1).first()
    unread_count = 0
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and user.is_staff:
        unread_count = ContactMessage.objects.filter(is_read=False).count()
    return {
        "site_profile": profile,
        "unread_messages": unread_count,
    }
