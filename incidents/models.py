from django.db import models
from django.contrib.auth.models import User


class Incident(models.Model):
    CATEGORY_CHOICES = [
        ('Phishing', 'Phishing Attack'),
        ('Malware', 'Malware / Ransomware'),
        ('Unauthorized Access', 'Unauthorized Access'),
        ('Data Breach', 'Data Leakage / Breach'),
        ('Network Attack', 'DDoS / Network Intrusion'),
        ('Other', 'Other Security Issue'),
    ]

    SEVERITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Critical', 'Critical'),
    ]

    STATUS_CHOICES = [
        ('Open', 'Open'),
        ('Under Review', 'Under Review'),
        ('Resolved', 'Resolved'),
        ('Rejected', 'Rejected'),
    ]

    reporter = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='reported_incidents', null=True, blank=True
    )
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='Phishing')
    description = models.TextField()
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='Medium')
    evidence = models.FileField(upload_to='screenshots/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Open')

    # Feature 4: Admin Review Fields
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_incidents'
    )
    admin_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"#{self.id} - {self.title} ({self.severity})"

    @property
    def is_image(self):
        if not self.evidence:
            return False
        name = self.evidence.name.lower()
        return name.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp'))


class AlertNotification(models.Model):
    ALERT_TYPES = [
        ('CRITICAL_ALERT', 'Critical Security Alert'),
        ('NEW_REPORT', 'New Incident Submitted'),
        ('REVIEW_UPDATE', 'Admin Review & Status Update'),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='alerts')
    alert_type = models.CharField(max_length=30, choices=ALERT_TYPES, default='NEW_REPORT')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.alert_type}] {self.title} -> {self.recipient.username}"