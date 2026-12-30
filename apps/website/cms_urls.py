from django.urls import path

from . import cms_views

app_name = 'website_cms'

urlpatterns = [
    path('', cms_views.cms_home, name='home'),
    path('homepage/', cms_views.cms_homepage_edit, name='homepage'),
    path('contact/', cms_views.cms_contact_edit, name='contact'),
    path('notices/', cms_views.cms_notice_list, name='notices'),
    path('notices/add/', cms_views.cms_notice_save, name='notice_add'),
    path('notices/<int:pk>/edit/', cms_views.cms_notice_save, name='notice_edit'),
    path('notices/<int:pk>/delete/', cms_views.cms_notice_delete, name='notice_delete'),
    path('gallery/', cms_views.cms_gallery_list, name='gallery'),
    path('gallery/add/', cms_views.cms_gallery_save, name='gallery_add'),
    path('gallery/<int:pk>/edit/', cms_views.cms_gallery_save, name='gallery_edit'),
    path('gallery/<int:pk>/delete/', cms_views.cms_gallery_delete, name='gallery_delete'),
    path('inquiries/', cms_views.cms_inquiries, name='inquiries'),
    path('inquiries/<int:pk>/toggle/', cms_views.cms_inquiry_toggle, name='inquiry_toggle'),
    path('audit-log/', cms_views.cms_audit_log, name='audit_log'),
]
