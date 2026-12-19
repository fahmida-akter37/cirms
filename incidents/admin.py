from django.contrib import admin
from .models import Incident, AlertNotification


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'category', 'severity', 'status', 'reporter', 'reviewed_by', 'created_at')
    list_filter = ('status', 'severity', 'category', 'created_at')
    search_fields = ('title', 'description', 'reporter__username', 'admin_notes')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AlertNotification)
class AlertNotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'alert_type', 'title', 'recipient', 'is_read', 'created_at')
    list_filter = ('alert_type', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'recipient__username')