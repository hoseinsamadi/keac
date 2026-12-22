"""
URL configuration for main project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from keac import crm, operations, bi, finance

urlpatterns = [
    path("admin/finance/", admin.site.admin_view(finance.dashboard), name="finance"),
    path("admin/finance/<int:pk>/", admin.site.admin_view(finance.document), name="finance_document"),
    path("admin/bi/", admin.site.admin_view(bi.dashboard), name="bi"),
    path("admin/operations/", admin.site.admin_view(operations.operations), name="operations"),
    path("admin/operations/<int:pk>/complete/", admin.site.admin_view(operations.complete_service), name="complete_service"),
    path("admin/crm/", admin.site.admin_view(crm.dashboard), name="crm"),
    path("admin/crm/convert/<int:pk>/", admin.site.admin_view(crm.convert), name="crm_convert"),
    path('admin/', admin.site.urls),
    path('',include('keac.urls'))
]
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
