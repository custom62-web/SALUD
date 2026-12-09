from django.contrib.auth import views as auth_views
from django.urls import path

from .views import choose_residence

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('residencial/', choose_residence, name='choose_residence'),
]
