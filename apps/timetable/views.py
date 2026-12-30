from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.core.models import User
from apps.core.permissions import role_required
from apps.students.models import SchoolClass

from .forms import TimetableSlotForm
from .models import TimetableSlot


@login_required
def timetable_view(request):
    """Display class-wise weekly timetable grid (Monday–Saturday)."""
    classes = SchoolClass.objects.all()
    class_id = request.GET.get('class_id', '')
    selected_class = classes.filter(id=int(class_id)).first() if class_id.isdigit() else classes.first()

    days = TimetableSlot.DayOfWeek.choices
    periods = range(1, 7)
    grid = []

    if selected_class:
        slots = TimetableSlot.objects.filter(school_class=selected_class).select_related('subject', 'teacher')
        slot_map = {(s.day_of_week, s.period_number): s for s in slots}
        for p in periods:
            row_cells = [slot_map.get((day_code, p)) for day_code, _ in days]
            grid.append({'period': p, 'cells': row_cells})

    return render(
        request,
        'timetable/timetable_view.html',
        {
            'classes': classes,
            'selected_class': selected_class,
            'days': days,
            'grid': grid,
            'can_manage': request.user.is_principal,
        },
    )


@role_required(User.Role.PRINCIPAL)
def timetable_manage(request):
    """Add or update a timetable slot (Principal only)."""
    form = TimetableSlotForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cd = form.cleaned_data
        slot, _ = TimetableSlot.objects.update_or_create(
            school_class=cd['school_class'],
            day_of_week=cd['day_of_week'],
            period_number=cd['period_number'],
            defaults={
                'start_time': cd['start_time'],
                'end_time': cd['end_time'],
                'subject': cd['subject'],
                'teacher': cd['teacher'],
            },
        )
        messages.success(request, f'Saved timetable slot: {slot}')
        return redirect(f"/timetable/?class_id={slot.school_class_id}")

    return render(request, 'timetable/timetable_form.html', {'form': form})
