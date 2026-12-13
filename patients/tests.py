from datetime import date

from django.test import SimpleTestCase
from django.utils.translation import override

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
