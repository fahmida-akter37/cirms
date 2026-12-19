from django.urls import path
from . import views

urlpatterns = [
    path('', views.role_redirect_view, name='home'),
    path('redirect/', views.role_redirect_view, name='role_redirect'),

    # Feature 1: Auth & RBAC
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Feature 2: User Portal
    path('dashboard/', views.user_dashboard_view, name='user_dashboard'),
    path('report/', views.report_incident_view, name='report_incident'),

    # Feature 4: Admin Review & Notifications
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('review/<int:incident_id>/', views.review_incident_view, name='review_incident'),
    path('notification/read/<int:alert_id>/', views.mark_notification_read_view, name='mark_notification_read'),
    path('notification/read-all/', views.mark_all_read_view, name='mark_all_read'),
]