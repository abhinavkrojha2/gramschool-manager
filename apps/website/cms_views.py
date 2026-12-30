from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.models import SchoolProfile, User
from apps.core.permissions import role_required

from .forms import GalleryItemForm, WebsiteContactForm, WebsiteHomepageForm, WebsiteNoticeForm
from .models import AdmissionInquiry, GalleryItem, Notice, WebsiteAuditLog, WebsiteSettings


def _log_audit(user, action, model_name, obj_id, summary):
    WebsiteAuditLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=str(obj_id or ''),
        summary=summary[:255],
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def cms_home(request):
    """Website CMS overview inside ERP."""
    return render(
        request,
        'website/cms/cms_home.html',
        {
            'notices_count': Notice.objects.filter(is_deleted=False).count(),
            'gallery_count': GalleryItem.objects.filter(is_deleted=False).count(),
            'inquiries_open': AdmissionInquiry.objects.filter(is_resolved=False).count(),
            'can_edit_homepage': request.user.is_principal or request.user.is_director,
            'can_delete': request.user.is_director,
        },
    )


@role_required(User.Role.PRINCIPAL)
def cms_homepage_edit(request):
    """Edit Homepage, About, Academics, Facilities & Section Toggles (Director & Principal)."""
    ws = WebsiteSettings.get_solo()
    form = WebsiteHomepageForm(request.POST or None, request.FILES or None, instance=ws)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.updated_by = request.user
        obj.save()
        _log_audit(request.user, 'UPDATE', 'WebsiteSettings', obj.pk, 'Updated homepage/about/academics CMS')
        messages.success(request, 'Website homepage & section settings updated.')
        return redirect('website_cms:homepage')
    return render(request, 'website/cms/homepage_form.html', {'form': form, 'ws': ws})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def cms_contact_edit(request):
    """Edit public contact details & address."""
    profile = SchoolProfile.get_solo()
    form = WebsiteContactForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        _log_audit(request.user, 'UPDATE', 'SchoolProfile', profile.pk, 'Updated public contact information')
        messages.success(request, 'Public contact information updated.')
        return redirect('website_cms:contact')
    return render(request, 'website/cms/contact_form.html', {'form': form})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def cms_notice_list(request):
    """Manage notices (non-deleted)."""
    notices = Notice.objects.filter(is_deleted=False)
    return render(
        request,
        'website/cms/notice_list.html',
        {'notices': notices, 'can_delete': request.user.is_director},
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def cms_notice_save(request, pk=None):
    """Create or edit a notice."""
    notice = get_object_or_404(Notice, pk=pk, is_deleted=False) if pk else None
    form = WebsiteNoticeForm(request.POST or None, instance=notice)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        if not obj.pk:
            obj.created_by = request.user
        obj.updated_by = request.user
        obj.save()
        _log_audit(request.user, 'UPDATE' if pk else 'CREATE', 'Notice', obj.pk, obj.title)
        messages.success(request, f'Notice saved: {obj.title}')
        return redirect('website_cms:notices')
    return render(request, 'website/cms/notice_form.html', {'form': form, 'is_edit': bool(pk)})


@role_required(User.Role.DIRECTOR)
def cms_notice_delete(request, pk):
    """Confirm and soft-delete a notice (Director only)."""
    notice = get_object_or_404(Notice, pk=pk, is_deleted=False)
    if request.method == 'POST':
        notice.is_deleted = True
        notice.is_published = False
        notice.updated_by = request.user
        notice.save(update_fields=['is_deleted', 'is_published', 'updated_by', 'updated_at'])
        _log_audit(request.user, 'DELETE', 'Notice', notice.pk, f'Soft-deleted notice: {notice.title}')
        messages.success(request, f'Notice "{notice.title}" moved to archive.')
        return redirect('website_cms:notices')
    return render(
        request,
        'website/cms/confirm_delete.html',
        {'object_label': notice.title, 'cancel_url': 'website_cms:notices'},
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def cms_gallery_list(request):
    """Manage gallery items."""
    items = GalleryItem.objects.filter(is_deleted=False)
    return render(
        request,
        'website/cms/gallery_list.html',
        {'items': items, 'can_delete': request.user.is_director},
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def cms_gallery_save(request, pk=None):
    """Upload or edit a gallery photograph."""
    item = get_object_or_404(GalleryItem, pk=pk, is_deleted=False) if pk else None
    form = GalleryItemForm(request.POST or None, request.FILES or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        if not obj.pk:
            obj.created_by = request.user
        obj.updated_by = request.user
        obj.save()
        _log_audit(request.user, 'UPDATE' if pk else 'CREATE', 'GalleryItem', obj.pk, obj.title)
        messages.success(request, f'Gallery item saved: {obj.title}')
        return redirect('website_cms:gallery')
    return render(request, 'website/cms/gallery_form.html', {'form': form, 'is_edit': bool(pk)})


@role_required(User.Role.DIRECTOR)
def cms_gallery_delete(request, pk):
    """Confirm and soft-delete a gallery photograph (Director only)."""
    item = get_object_or_404(GalleryItem, pk=pk, is_deleted=False)
    if request.method == 'POST':
        item.is_deleted = True
        item.is_published = False
        item.updated_by = request.user
        item.save(update_fields=['is_deleted', 'is_published', 'updated_by', 'updated_at'])
        _log_audit(request.user, 'DELETE', 'GalleryItem', item.pk, f'Soft-deleted gallery item: {item.title}')
        messages.success(request, f'Gallery photo "{item.title}" removed.')
        return redirect('website_cms:gallery')
    return render(
        request,
        'website/cms/confirm_delete.html',
        {'object_label': item.title, 'cancel_url': 'website_cms:gallery'},
    )


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
def cms_inquiries(request):
    """View and resolve parent admission inquiries."""
    inquiries = AdmissionInquiry.objects.select_related('target_class')
    return render(request, 'website/cms/inquiries.html', {'inquiries': inquiries})


@role_required(User.Role.PRINCIPAL, User.Role.OFFICE_STAFF)
@require_POST
def cms_inquiry_toggle(request, pk):
    inquiry = get_object_or_404(AdmissionInquiry, pk=pk)
    inquiry.is_resolved = not inquiry.is_resolved
    inquiry.save(update_fields=['is_resolved'])
    _log_audit(request.user, 'UPDATE', 'AdmissionInquiry', inquiry.pk, f'Toggled resolved={inquiry.is_resolved}')
    return redirect('website_cms:inquiries')


@role_required(User.Role.PRINCIPAL)
def cms_audit_log(request):
    """View Website CMS audit trail (Director & Principal only)."""
    logs = WebsiteAuditLog.objects.select_related('user')[:100]
    return render(request, 'website/cms/audit_log.html', {'logs': logs})
