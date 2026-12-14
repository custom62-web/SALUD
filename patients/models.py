from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

from accounts.models import Residence


class Patient(models.Model):
    residence = models.ForeignKey(Residence, on_delete=models.PROTECT, related_name='patients')
    first_name = models.CharField('nombres', max_length=100)
    last_name = models.CharField('apellidos', max_length=100)
    preferred_name = models.CharField('nombre preferido', max_length=100, blank=True)
    document_number = models.CharField('documento', max_length=40, blank=True)
    date_of_birth = models.DateField('fecha de nacimiento')
    admission_date = models.DateField('fecha de ingreso', default=timezone.localdate)
    room = models.CharField('habitación', max_length=40, blank=True)
    emergency_contact_name = models.CharField('contacto de emergencia', max_length=160, blank=True)
    emergency_contact_phone = models.CharField('teléfono de emergencia', max_length=40, blank=True)
    personal_history = models.TextField('antecedentes personales', blank=True)
    allergies_and_alerts = models.TextField('alergias y alertas', blank=True)
    is_active = models.BooleanField('activo en el residencial', default=True)
    unarchived_on = models.DateField('último desarchivado', null=True, editable=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='patients_created')
    created_at = models.DateTimeField('creado', auto_now_add=True)
    updated_at = models.DateTimeField('actualizado', auto_now=True)

    class Meta:
        ordering = ['last_name', 'first_name']
        indexes = [models.Index(fields=['residence', 'is_active', 'last_name'])]
        constraints = [
            models.UniqueConstraint(
                fields=['residence', 'document_number'],
                condition=~models.Q(document_number=''),
                name='unique_patient_document_per_residence',
            ),
        ]
        verbose_name = 'paciente'
        verbose_name_plural = 'pacientes'

    def __str__(self):
        return f'{self.last_name}, {self.first_name}'

    @property
    def display_name(self):
        return self.preferred_name or f'{self.first_name} {self.last_name}'


class Medication(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='medications')
    name = models.CharField('medicación', max_length=160)
    dose = models.CharField('dosis', max_length=100, blank=True)
    route = models.CharField('vía', max_length=80, blank=True)
    schedule = models.CharField('horario o frecuencia', max_length=160)
    instructions = models.TextField('indicaciones', blank=True)
    started_on = models.DateField('desde', default=timezone.localdate)
    ended_on = models.DateField('hasta', null=True, blank=True)
    is_active = models.BooleanField('vigente', default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='medications_recorded')
    created_at = models.DateTimeField('registrado', auto_now_add=True)

    class Meta:
        ordering = ['-is_active', 'name']
        verbose_name = 'medicación'
        verbose_name_plural = 'medicación'

    def __str__(self):
        return self.name


class NutritionPlan(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='nutrition_plans')
    title = models.CharField('plan', max_length=160)
    details = models.TextField('detalle del plan')
    restrictions = models.TextField('restricciones', blank=True)
    starts_on = models.DateField('desde', default=timezone.localdate)
    ends_on = models.DateField('hasta', null=True, blank=True)
    is_active = models.BooleanField('vigente', default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='nutrition_plans_recorded')
    created_at = models.DateTimeField('registrado', auto_now_add=True)

    class Meta:
        ordering = ['-is_active', '-starts_on']
        verbose_name = 'plan de nutrición'
        verbose_name_plural = 'planes de nutrición'

    def __str__(self):
        return self.title


class Assessment(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='assessments')
    name = models.CharField('test o evaluación', max_length=160)
    completed_on = models.DateField('fecha', default=timezone.localdate)
    result = models.TextField('resultado', blank=True)
    notes = models.TextField('observaciones', blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='assessments_recorded')
    created_at = models.DateTimeField('registrado', auto_now_add=True)

    class Meta:
        ordering = ['-completed_on', '-created_at']
        verbose_name = 'test o evaluación'
        verbose_name_plural = 'tests y evaluaciones'

    def __str__(self):
        return f'{self.name} — {self.completed_on:%d/%m/%Y}'


def patient_upload_path(instance, filename):
    return f'clinical/{instance.patient.residence_id}/{instance.patient_id}/{filename}'


class PatientAttachment(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='attachments')
    title = models.CharField('nombre del estudio o documento', max_length=160)
    document_date = models.DateField('fecha del estudio', null=True, blank=True)
    file = models.FileField(
        'archivo',
        upload_to=patient_upload_path,
        validators=[FileExtensionValidator(['pdf', 'png', 'jpg', 'jpeg'])],
    )
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='patient_attachments_uploaded')
    uploaded_at = models.DateTimeField('cargado', auto_now_add=True)

    class Meta:
        ordering = ['-document_date', '-uploaded_at']
        verbose_name = 'estudio o documento'
        verbose_name_plural = 'estudios y documentos'

    def __str__(self):
        return self.title


class ShiftNote(models.Model):
    class Shift(models.TextChoices):
        ONE = '1', 'Turno 1'
        TWO = '2', 'Turno 2'
        THREE = '3', 'Turno 3'
        FOUR = '4', 'Turno 4'

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='shift_notes')
    shift = models.CharField('turno', max_length=1, choices=Shift.choices)
    content = models.TextField('novedad')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='shift_notes_written')
    created_at = models.DateTimeField('fecha y hora', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'novedad de enfermería'
        verbose_name_plural = 'novedades de enfermería'

    def __str__(self):
        return f'{self.get_shift_display()} — {self.patient}'

