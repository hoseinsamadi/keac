from django.urls import path

from . import views

urlpatterns = [
    path("", views.http_index, name="home"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    path("sitemap.xml", views.sitemap_xml, name="sitemap_xml"),
    path("services/", views.services, name="services"),
    path("services/<slug:slug>/", views.service_detail, name="service_detail"),
    path("about/", views.about, name="about"),
    path("team/", views.team, name="team"),
    path("projects/", views.projects, name="projects"),
    path("products/", views.products, name="products"),
    path("contact/", views.contact, name="contact"),
]

