from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import Group

from .models import Membership, Residence, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_active', 'is_staff')


@admin.register(Residence)
class ResidenceAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'legal_name', 'email')


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'residence', 'role', 'is_active', 'created_at')
    list_filter = ('role', 'is_active', 'residence')
    search_fields = ('user__username', 'user__email', 'residence__name')


admin.site.unregister(Group)
