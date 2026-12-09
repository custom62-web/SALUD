from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """A person who can hold different roles in one or more residences."""


class Residence(models.Model):
    """A customer organization; records belonging to it must stay tenant-scoped."""

    name = models.CharField('nombre', max_length=160)
    legal_name = models.CharField('razón social', max_length=200, blank=True)
    email = models.EmailField('correo electrónico', blank=True)
    phone = models.CharField('teléfono', max_length=40, blank=True)
    is_active = models.BooleanField('activa', default=True)
    created_at = models.DateTimeField('creada', default=timezone.now, editable=False)

    class Meta:
        ordering = ['name']
        verbose_name = 'residencial'
        verbose_name_plural = 'residenciales'

    def __str__(self):
        return self.name


class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER = 'owner', 'Titular'
        ADMIN = 'admin', 'Administrador'
        NURSE = 'nurse', 'Enfermería'
        CLINICIAN = 'clinician', 'Profesional de salud'
        NUTRITIONIST = 'nutritionist', 'Nutricionista'

    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='memberships')
    residence = models.ForeignKey(Residence, on_delete=models.PROTECT, related_name='memberships')
    role = models.CharField('rol', max_length=20, choices=Role.choices)
    is_active = models.BooleanField('activa', default=True)
    created_at = models.DateTimeField('creada', default=timezone.now, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'residence'],
                name='unique_user_residence_membership',
            ),
        ]
        ordering = ['residence__name', 'user__username']
        verbose_name = 'membresía'
        verbose_name_plural = 'membresías'

    def __str__(self):
        return f'{self.user} — {self.residence} ({self.get_role_display()})'
