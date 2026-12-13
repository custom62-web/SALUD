from django import forms
from django.core.exceptions import ValidationError

from .models import Assessment, Medication, NutritionPlan, Patient, PatientAttachment, ShiftNote


class PatientDateInput(forms.DateInput):
    def __init__(self):
        super().__init__(format='%Y-%m-%d', attrs={
            'type': 'date', 'lang': 'es-UY', 'class': 'patient-date',
        })


class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = [
            'first_name', 'last_name', 'preferred_name', 'document_number',
            'date_of_birth', 'admission_date', 'room', 'emergency_contact_name',
            'emergency_contact_phone', 'personal_history', 'allergies_and_alerts',
        ]
        widgets = {
            'date_of_birth': PatientDateInput(),
            'admission_date': PatientDateInput(),
            'personal_history': forms.Textarea(attrs={'rows': 4}),
            'allergies_and_alerts': forms.Textarea(attrs={'rows': 3}),
        }


class MedicationForm(forms.ModelForm):
    class Meta:
        model = Medication
        fields = ['name', 'dose', 'route', 'schedule', 'instructions', 'started_on']
        widgets = {'started_on': forms.DateInput(attrs={'type': 'date'}), 'instructions': forms.Textarea(attrs={'rows': 3})}


class NutritionPlanForm(forms.ModelForm):
    class Meta:
        model = NutritionPlan
        fields = ['title', 'details', 'restrictions', 'starts_on']
        widgets = {'starts_on': forms.DateInput(attrs={'type': 'date'}), 'details': forms.Textarea(attrs={'rows': 4}), 'restrictions': forms.Textarea(attrs={'rows': 3})}


class AssessmentForm(forms.ModelForm):
    class Meta:
        model = Assessment
        fields = ['name', 'completed_on', 'result', 'notes']
        widgets = {'completed_on': forms.DateInput(attrs={'type': 'date'}), 'result': forms.Textarea(attrs={'rows': 3}), 'notes': forms.Textarea(attrs={'rows': 3})}


class PatientAttachmentForm(forms.ModelForm):
    class Meta:
        model = PatientAttachment
        fields = ['title', 'document_date', 'file']
        widgets = {'document_date': forms.DateInput(attrs={'type': 'date'})}

    def clean_file(self):
        uploaded = self.cleaned_data['file']
        if uploaded.size > 10 * 1024 * 1024:
            raise ValidationError('El archivo no puede superar los 10 MB.')
        return uploaded


class ShiftNoteForm(forms.ModelForm):
    class Meta:
        model = ShiftNote
        fields = ['shift', 'content']
        widgets = {'content': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe la novedad con claridad y hechos observables.'})}
