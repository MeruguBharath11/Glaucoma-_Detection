from django.urls import path
from . import admin_views

app_name = 'dashboard'

urlpatterns = [
    path('admin-dashboard/', admin_views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/results/', admin_views.admin_dashboard, name='results_list'),
    path('admin-dashboard/download/', admin_views.download_results_csv, name='download_results'),
    path('admin-dashboard/users/', admin_views.manage_users, name='manage_users'),
    path('admin-dashboard/users/edit/<int:uid>/', admin_views.user_edit, name='user_edit'),
    path('admin-dashboard/users/delete/<int:uid>/', admin_views.user_delete, name='user_delete'),
]