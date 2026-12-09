# Cuidados — gestión de residenciales

Aplicación Django + PostgreSQL para administrar pacientes y centralizar su información clínica dentro de cada residencial.

## Ejecutar en desarrollo

1. Activa el entorno en PowerShell: `.\.venv\Scripts\Activate.ps1`
2. Inicia Django: `python manage.py runserver`
3. Abre `http://127.0.0.1:8000/` e ingresa por `/accounts/login/`.

Las credenciales locales de base de datos y del administrador están en `.env`; ese archivo está excluido de Git. Para crear otra cuenta administradora: `python manage.py createsuperuser`. En Django Admin se gestionan residenciales, usuarios y membresías/roles.

## Funciones disponibles

- Inicio de sesión y ámbito de trabajo por residencial.
- ABM de pacientes: alta, edición y archivo de ficha. Archivar conserva el historial clínico.
- Ficha con antecedentes personales, alergias/alertas, contacto de emergencia y habitación.
- Registros de medicación, nutrición, tests/evaluaciones y novedades por uno de cuatro turnos.
- Adjuntos PDF/JPG/PNG de hasta 10 MB, servidos mediante una vista que comprueba primero el acceso al residencial.
- Vista de impresión de la ficha, que también permite guardar como PDF desde el navegador.

Todas las consultas de pacientes se limitan al residencial activo del usuario. Las novedades registran autor, fecha y turno. No cargues información real de pacientes en entornos de desarrollo o demostración.
