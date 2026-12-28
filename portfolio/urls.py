from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("kirish/", views.OwnerLoginView.as_view(), name="login"),
    path("chiqish/", auth_views.LogoutView.as_view(), name="logout"),
    path("boshqaruv/", views.dashboard, name="dashboard"),
    path("boshqaruv/profil/", views.profile_edit, name="profile_edit"),
    path("boshqaruv/ko'nikmalar/", views.skill_list, name="skill_list"),
    path("boshqaruv/ko'nikmalar/yangi/", views.skill_create, name="skill_create"),
    path("boshqaruv/ko'nikmalar/<int:pk>/tahrirlash/", views.skill_edit, name="skill_edit"),
    path("boshqaruv/ko'nikmalar/<int:pk>/o'chirish/", views.skill_delete, name="skill_delete"),
    path("boshqaruv/ishlar/", views.project_list, name="project_list"),
    path("boshqaruv/ishlar/yangi/", views.project_create, name="project_create"),
    path("boshqaruv/ishlar/<int:pk>/tahrirlash/", views.project_edit, name="project_edit"),
    path("boshqaruv/ishlar/<int:pk>/o'chirish/", views.project_delete, name="project_delete"),
    path("boshqaruv/xabarlar/", views.message_list, name="message_list"),
    path("boshqaruv/xabarlar/<int:pk>/holat/", views.message_toggle, name="message_toggle"),
    path("boshqaruv/xabarlar/<int:pk>/o'chirish/", views.message_delete, name="message_delete"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    path("sitemap.xml", views.sitemap_xml, name="sitemap_xml"),
]
