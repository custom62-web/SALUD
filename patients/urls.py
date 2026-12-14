from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('pacientes/', views.patient_list, name='patient_list'),
    path('pacientes/nuevo/', views.patient_create, name='patient_create'),
    path('pacientes/<int:patient_id>/', views.patient_detail, name='patient_detail'),
    path('pacientes/<int:patient_id>/editar/', views.patient_update, name='patient_update'),
    path('pacientes/<int:patient_id>/archivar/', views.patient_deactivate, name='patient_deactivate'),
    path('pacientes/<int:patient_id>/desarchivar/', views.patient_unarchive, name='patient_unarchive'),
    path('pacientes/<int:patient_id>/registro/<slug:record_type>/nuevo/', views.record_create, name='record_create'),
    path('pacientes/<int:patient_id>/medicacion/<int:medication_id>/finalizar/', views.medication_end, name='medication_end'),
    path('pacientes/<int:patient_id>/documentos/<int:attachment_id>/descargar/', views.attachment_download, name='attachment_download'),
]
