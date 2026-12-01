from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    path('reader/dashboard/', views.reader_dashboard, name='reader_dashboard'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),

    path('profile/', views.user_profile, name='profile'),
    path('settings/', views.user_settings, name='settings'),
]