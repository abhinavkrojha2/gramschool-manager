from django.contrib import admin

from .models import AdmissionInquiry, GalleryItem, Notice, WebsiteAuditLog, WebsiteSettings


@admin.register(WebsiteSettings)
class WebsiteSettingsAdmin(admin.ModelAdmin):
    list_display = ('hero_title', 'updated_by', 'updated_at')


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'published_date', 'is_pinned', 'is_published', 'is_deleted')
    list_filter = ('category', 'is_published', 'is_deleted', 'is_pinned', 'published_date')
    search_fields = ('title', 'title_hi', 'content')


@admin.register(GalleryItem)
class GalleryItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'is_published', 'is_deleted', 'created_at')
    list_filter = ('category', 'is_published', 'is_deleted')
    search_fields = ('title', 'caption')


@admin.register(AdmissionInquiry)
class AdmissionInquiryAdmin(admin.ModelAdmin):
    list_display = ('student_name', 'parent_name', 'phone', 'target_class', 'is_resolved', 'created_at')
    list_filter = ('is_resolved', 'target_class', 'created_at')
    search_fields = ('student_name', 'parent_name', 'phone')


@admin.register(WebsiteAuditLog)
class WebsiteAuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'action', 'model_name', 'summary')
    list_filter = ('action', 'model_name')
