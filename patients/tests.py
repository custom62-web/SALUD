from datetime import date

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import override

from accounts.models import Membership, Residence, User

from .forms import PatientForm
from .models import Patient


class PatientFormTests(SimpleTestCase):
    def test_spanish_date_from_native_picker(self):
        form = PatientForm()
        for name in ('date_of_birth', 'admission_date'):
            self.assertEqual(form.fields[name].clean('3/12/2026'), date(2026, 12, 3))

    @override('es')
    def test_edit_preserves_dates_when_changing_room(self):
        patient = Patient(
            first_name='Ana', last_name='Pérez',
            date_of_birth=date(1950, 12, 3), admission_date=date(2026, 12, 10),
        )
        form = PatientForm(instance=patient)
        data = {'first_name': 'Ana', 'last_name': 'Pérez', 'room': '8'}
        for field in ('date_of_birth', 'admission_date'):
            value = getattr(patient, field).isoformat()
            self.assertIn('type="date"', form[field].as_widget())
            self.assertIn('lang="es-UY"', form[field].as_widget())
            self.assertIn(f'value="{value}"', form[field].as_widget())
            data[field] = value
            if form[field].field.show_hidden_initial:
                data[form[field].html_initial_name] = value

        edit = PatientForm(data, instance=patient)
        self.assertTrue(edit.is_valid(), edit.errors)
        self.assertEqual(edit.changed_data, ['room'])
        self.assertEqual(edit.cleaned_data['admission_date'], date(2026, 12, 10))
        self.assertEqual(edit.cleaned_data['date_of_birth'], date(1950, 12, 3))


class ArchivedPatientTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username='test-admin')
        residence = Residence.objects.create(name='Centro')
        self.membership = Membership.objects.create(
            user=user, residence=residence, role=Membership.Role.ADMIN,
        )
        self.patient = Patient.objects.create(
            residence=residence, first_name='Ana', last_name='Pérez',
            date_of_birth=date(1950, 12, 3), created_by=user, is_active=False,
        )
        self.patient.shift_notes.create(author=user, shift='1', content='Nota previa')
        self.medication = self.patient.medications.create(name='Ejemplo', created_by=user)
        self.client.force_login(user)
        self.detail = reverse('patient_detail', args=[self.patient.pk])
        self.restore = reverse('patient_unarchive', args=[self.patient.pk])

    def test_archive_is_read_only(self):
        response = self.client.get(self.detail)
        self.assertContains(response, 'Nota previa')
        self.assertContains(response, 'Desarchivar')
        for text in ('Editar', 'Registrar novedad', 'Registra la primera', 'Finalizar',
                     '+ Agregar', '+ Adjuntar', 'Último desarchivado'):
            self.assertNotContains(response, text)
        pk = self.patient.pk
        for name, args in [('patient_update', [pk]), ('patient_deactivate', [pk]),
                           ('record_create', [pk, 'novedad'])]:
            url = reverse(name, args=args)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url).status_code, 403)
        end = reverse('medication_end', args=[pk, self.medication.pk])
        self.assertEqual(self.client.post(end).status_code, 403)

    def test_restore_returns_to_editable_detail(self):
        self.assertEqual(self.client.get(self.restore).status_code, 405)
        response = self.client.post(self.restore, follow=True)
        self.patient.refresh_from_db()
        self.assertTrue(self.patient.is_active)
        self.assertEqual(self.patient.unarchived_on, timezone.localdate())
        self.assertContains(response, 'Último desarchivado')
        self.assertContains(response, 'Editar ficha')
        self.assertContains(response, 'Registrar novedad')
        self.assertNotContains(response, 'Desarchivar')
        self.assertEqual(self.client.post(self.restore).status_code, 404)

    def test_restore_requires_archive_role_and_same_residence(self):
        self.membership.role = Membership.Role.NURSE
        self.membership.save()
        self.assertNotContains(self.client.get(self.detail), 'Desarchivar')
        self.assertEqual(self.client.post(self.restore).status_code, 403)
        self.membership.role = Membership.Role.OWNER
        self.membership.residence = Residence.objects.create(name='Otro centro')
        self.membership.save()
        self.assertEqual(self.client.post(self.restore).status_code, 404)
