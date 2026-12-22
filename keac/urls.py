from django.urls import path

from . import views, support
from django.contrib.auth.views import LogoutView

urlpatterns = [
    path("support/login/", support.PortalLogin.as_view(), name="support_login"),
    path("support/logout/", LogoutView.as_view(next_page="support_login"), name="support_logout"),
    path("support/", support.portal, name="support"),
    path("support/new/", support.portal, {"create": True}, name="ticket_new"),
    path("support/<int:pk>/", support.portal, name="ticket"),
    path("magazine/", views.magazine, name="magazine"),
    path("magazine/<str:slug>/", views.post, name="post"),
    path("media/magazine/<path:filename>", views.cover, name="cover"),
    path("media/company-documents/<path:filename>", views.document, name="document"),
    path("", views.http_index, name="home"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    path("sitemap.xml", views.sitemap_xml, name="sitemap_xml"),
    path("services/", views.services, name="services"),
    path("services/<slug:slug>/", views.service_detail, name="service_detail"),
    path("about/", views.about, name="about"),
    path("team/", views.team, name="team"),
    path("projects/", views.projects, name="projects"),
    path("products/id/<int:pk>/", views.product, name="product_id"),
    path("products/<str:slug>/", views.product, name="product"),
    path("media/products/<path:filename>", views.product_image),
    path("products/", views.products, name="products"),
    path("contact/", views.contact, name="contact"),
]

