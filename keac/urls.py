from django.urls import path

from . import views

urlpatterns = [
    path("", views.http_index, name="home"),
    path("services/", views.services, name="services"),
    path("services/<slug:slug>/", views.service_detail, name="service_detail"),
    path("about/", views.about, name="about"),
    path("team/", views.team, name="team"),
    path("projects/", views.projects, name="projects"),
    path("products/", views.products, name="products"),
    path("contact/", views.contact, name="contact"),
]

