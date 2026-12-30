"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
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
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.core import views as core_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('sw.js', core_views.service_worker, name='service_worker'),
    path('', include('apps.website.urls')),
    path('erp/', include('apps.core.urls')),
    path('erp/website/', include('apps.website.cms_urls')),
    path('erp/students/', include('apps.students.urls')),
    path('erp/teachers/', include('apps.teachers.urls')),
    path('erp/attendance/', include('apps.attendance.urls')),
    path('erp/fees/', include('apps.fees.urls')),
    path('erp/exams/', include('apps.exams.urls')),
    path('erp/timetable/', include('apps.timetable.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
