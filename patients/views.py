from functools import wraps
from pathlib import Path

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from accounts.models import Membership
from accounts.views import residence_required

from .forms import AssessmentForm, MedicationForm, NutritionPlanForm, PatientAttachmentForm, PatientForm, ShiftNoteForm
from .models import Assessment, Medication, NutritionPlan, Patient, PatientAttachment, ShiftNote


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.active_membership.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def scoped_patient(request, patient_id, *, editable=False):
    patients = Patient.objects.all()
    if editable and request.method == 'POST':
        patients = patients.select_for_update()
    patient = get_object_or_404(
        patients,
        pk=patient_id,
        residence=request.active_residence,
    )
    if editable and not patient.is_active:
        raise PermissionDenied
    return patient


@residence_required
def dashboard(request):
    patients = Patient.objects.filter(residence=request.active_residence)
    active_patients = patients.filter(is_active=True)
    context = {
        'active_count': active_patients.count(),
        'inactive_count': patients.filter(is_active=False).count(),
        'recent_patients': active_patients.order_by('-admission_date', '-created_at')[:5],
    }
    return render(request, 'patients/dashboard.html', context)


@residence_required
def patient_list(request):
    patients = Patient.objects.filter(residence=request.active_residence)
    status = request.GET.get('estado', 'activos')
    if status == 'activos':
        patients = patients.filter(is_active=True)
    elif status == 'inactivos':
        patients = patients.filter(is_active=False)
    query = request.GET.get('q', '').strip()
    if query:
        patients = patients.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(preferred_name__icontains=query)
            | Q(document_number__icontains=query)
            | Q(room__icontains=query)
        )
    return render(request, 'patients/patient_list.html', {
        'patients': patients,
        'query': query,
        'status': status,
        'count': patients.count(),
    })


@residence_required
def patient_create(request):
    if request.method == 'POST':
        form = PatientForm(request.POST)
        if form.is_valid():
            patient = form.save(commit=False)
            patient.residence = request.active_residence
            patient.created_by = request.user
            patient.save()
            messages.success(request, f'La ficha de {patient.display_name} quedó creada.')
            return redirect('patient_detail', patient_id=patient.pk)
    else:
        form = PatientForm()
    return render(request, 'patients/patient_form.html', {'form': form, 'page_title': 'Nuevo paciente'})


@residence_required
def patient_detail(request, patient_id):
    patient = scoped_patient(request, patient_id)
    return render(request, 'patients/patient_detail.html', {
        'patient': patient,
        'medications': patient.medications.all(),
        'nutrition_plans': patient.nutrition_plans.all(),
        'assessments': patient.assessments.select_related('recorded_by').all(),
        'attachments': patient.attachments.select_related('uploaded_by').all(),
        'notes': patient.shift_notes.select_related('author').all()[:30],
        'can_manage_archive': request.active_membership.role in {Membership.Role.OWNER, Membership.Role.ADMIN},
    })


@residence_required
@transaction.atomic
def patient_update(request, patient_id):
    patient = scoped_patient(request, patient_id, editable=True)
    if request.method == 'POST':
        form = PatientForm(request.POST, instance=patient)
        if form.is_valid():
            form.save()
            messages.success(request, 'La ficha del paciente se actualizó.')
            return redirect('patient_detail', patient_id=patient.pk)
    else:
        form = PatientForm(instance=patient)
    return render(request, 'patients/patient_form.html', {
        'form': form,
        'patient': patient,
        'page_title': f'Editar ficha: {patient.display_name}',
    })


@residence_required
@roles_required(Membership.Role.OWNER, Membership.Role.ADMIN)
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def patient_deactivate(request, patient_id):
    patient = scoped_patient(request, patient_id, editable=True)
    if request.method == 'POST':
        patient.is_active = False
        patient.save(update_fields=['is_active', 'updated_at'])
        messages.success(request, f'{patient.display_name} quedó fuera de la lista de pacientes activos. Su ficha se conserva.')
        return redirect('patient_list')
    return render(request, 'patients/patient_deactivate.html', {'patient': patient})


@residence_required
@roles_required(Membership.Role.OWNER, Membership.Role.ADMIN)
@require_POST
def patient_unarchive(request, patient_id):
    restored = Patient.objects.filter(
        pk=patient_id, residence=request.active_residence, is_active=False,
    ).update(is_active=True, unarchived_on=timezone.localdate(), updated_at=timezone.now())
    if not restored:
        raise Http404
    messages.success(request, 'La ficha se desarchivó y vuelve a estar activa.')
    return redirect('patient_detail', patient_id=patient_id)


RECORD_TYPES = {
    'medicacion': ('Medicación', MedicationForm, Medication, 'created_by'),
    'nutricion': ('Plan de nutrición', NutritionPlanForm, NutritionPlan, 'created_by'),
    'evaluacion': ('Test o evaluación', AssessmentForm, Assessment, 'recorded_by'),
    'estudio': ('Estudio o documento', PatientAttachmentForm, PatientAttachment, 'uploaded_by'),
    'novedad': ('Novedad de enfermería', ShiftNoteForm, ShiftNote, 'author'),
}


@residence_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def record_create(request, patient_id, record_type):
    patient = scoped_patient(request, patient_id, editable=True)
    try:
        title, form_class, model, author_field = RECORD_TYPES[record_type]
    except KeyError as exc:
        raise Http404 from exc
    if request.method == 'POST':
        form = form_class(request.POST, request.FILES)
        if form.is_valid():
            record = form.save(commit=False)
            record.patient = patient
            setattr(record, author_field, request.user)
            record.save()
            messages.success(request, f'{title} agregado a la ficha de {patient.display_name}.')
            return redirect('patient_detail', patient_id=patient.pk)
    else:
        form = form_class()
    return render(request, 'patients/record_form.html', {
        'form': form,
        'patient': patient,
        'record_title': title,
        'record_type': record_type,
        'is_upload': model is PatientAttachment,
    })


@residence_required
@require_POST
@transaction.atomic
def medication_end(request, patient_id, medication_id):
    patient = scoped_patient(request, patient_id, editable=True)
    medication = get_object_or_404(patient.medications, pk=medication_id, is_active=True)
    medication.is_active = False
    medication.ended_on = medication.ended_on or timezone.localdate()
    medication.save(update_fields=['is_active', 'ended_on'])
    messages.success(request, f'Se marcó como finalizada la medicación {medication.name}.')
    return redirect('patient_detail', patient_id=patient.pk)


@residence_required
def attachment_download(request, patient_id, attachment_id):
    patient = scoped_patient(request, patient_id)
    attachment = get_object_or_404(patient.attachments, pk=attachment_id)
    try:
        file_handle = attachment.file.open('rb')
    except (FileNotFoundError, OSError) as exc:
        raise Http404 from exc
    return FileResponse(
        file_handle,
        as_attachment=True,
        filename=Path(attachment.file.name).name,
    )
