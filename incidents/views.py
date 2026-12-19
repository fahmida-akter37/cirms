from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from .models import Incident, AlertNotification
from .forms import UserRegisterForm, IncidentReportForm, AdminReviewForm


def is_admin_user(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


# Feature 1: Authentication & Role-Based Redirect
def login_view(request):
    if request.user.is_authenticated:
        return redirect('role_redirect')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('role_redirect')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'incidents/login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('role_redirect')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_staff = False  # Default role: Normal Reporter
            user.save()
            messages.success(request, 'Account created successfully! Please log in.')
            return redirect('login')
    else:
        form = UserRegisterForm()

    return render(request, 'incidents/register.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def role_redirect_view(request):
    if is_admin_user(request.user):
        return redirect('admin_dashboard')
    return redirect('user_dashboard')


# Feature 2 & 3: User Dashboard & Incident Reporting Portal (Stored in MySQL)
@login_required
def user_dashboard_view(request):
    if is_admin_user(request.user):
        return redirect('admin_dashboard')

    my_incidents = Incident.objects.filter(reporter=request.user)
    notifications = AlertNotification.objects.filter(recipient=request.user)
    unread_count = notifications.filter(is_read=False).count()

    context = {
        'incidents': my_incidents,
        'notifications': notifications[:10],
        'unread_count': unread_count,
        'total_count': my_incidents.count(),
        'open_count': my_incidents.filter(status='Open').count(),
        'review_count': my_incidents.filter(status='Under Review').count(),
        'resolved_count': my_incidents.filter(status='Resolved').count(),
    }
    return render(request, 'incidents/dashboard.html', context)


@login_required
def report_incident_view(request):
    if request.method == 'POST':
        form = IncidentReportForm(request.POST, request.FILES)
        if form.is_valid():
            incident = form.save(commit=False)
            incident.reporter = request.user
            incident.save()

            # Feature 4: Generate Alert Notifications for all Admins
            admins = User.objects.filter(is_staff=True)
            is_critical = incident.severity in ['High', 'Critical']
            alert_type = 'CRITICAL_ALERT' if is_critical else 'NEW_REPORT'
            alert_title = (
                f"CRITICAL ALERT: {incident.severity} Severity Incident (#INC-{incident.id:04d})"
                if is_critical
                else f"New Incident Reported (#INC-{incident.id:04d})"
            )
            alert_msg = (
                f"User '{request.user.username}' reported '{incident.title}' "
                f"[{incident.category} | Severity: {incident.severity}]. Immediate review required."
            )

            for admin_user in admins:
                AlertNotification.objects.create(
                    recipient=admin_user,
                    incident=incident,
                    alert_type=alert_type,
                    title=alert_title,
                    message=alert_msg,
                )

            # Dispatch Automated Email Alert for High/Critical Incidents
            if is_critical:
                admin_emails = [a.email for a in admins if a.email] or ['soc-admin@cirms.local']
                send_mail(
                    subject=f"[CIRMS SECURITY ALERT] {incident.severity}: {incident.title}",
                    message=f"{alert_msg}\n\nDescription:\n{incident.description}",
                    from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'alerts@cirms.local'),
                    recipient_list=admin_emails,
                    fail_silently=True,
                )

            return render(request, 'incidents/success.html', {
                'incident': incident,
                'is_critical': is_critical,
            })
    else:
        form = IncidentReportForm()

    unread_count = AlertNotification.objects.filter(recipient=request.user, is_read=False).count()
    return render(request, 'incidents/report.html', {'form': form, 'unread_count': unread_count})


# Feature 4: Admin Review & Alert Notification System (Protected by RBAC)
@login_required
@user_passes_test(is_admin_user, login_url='user_dashboard')
def admin_dashboard_view(request):
    severity_filter = request.GET.get('severity', '')
    status_filter = request.GET.get('status', '')

    incidents = Incident.objects.all()
    if severity_filter:
        incidents = incidents.filter(severity=severity_filter)
    if status_filter:
        incidents = incidents.filter(status=status_filter)

    alerts = AlertNotification.objects.filter(recipient=request.user)
    unread_alerts = alerts.filter(is_read=False)

    context = {
        'incidents': incidents,
        'alerts': alerts[:15],
        'unread_alerts': unread_alerts,
        'unread_count': unread_alerts.count(),
        'total_incidents': Incident.objects.count(),
        'critical_open': Incident.objects.filter(severity__in=['High', 'Critical']).exclude(status='Resolved').count(),
        'under_review': Incident.objects.filter(status='Under Review').count(),
        'resolved_count': Incident.objects.filter(status='Resolved').count(),
        'severity_filter': severity_filter,
        'status_filter': status_filter,
    }
    return render(request, 'incidents/admin_dashboard.html', context)


@login_required
@user_passes_test(is_admin_user, login_url='user_dashboard')
def review_incident_view(request, incident_id):
    incident = get_object_or_404(Incident, id=incident_id)

    # Mark admin alerts related to this incident as read upon opening
    AlertNotification.objects.filter(recipient=request.user, incident=incident, is_read=False).update(is_read=True)

    if request.method == 'POST':
        old_status = incident.status
        form = AdminReviewForm(request.POST, instance=incident)
        if form.is_valid():
            reviewed_incident = form.save(commit=False)
            reviewed_incident.reviewed_by = request.user
            reviewed_incident.save()

            # Send Review Notification back to the Reporter
            if reviewed_incident.reporter:
                note_preview = reviewed_incident.admin_notes or "No additional remarks."
                AlertNotification.objects.create(
                    recipient=reviewed_incident.reporter,
                    incident=reviewed_incident,
                    alert_type='REVIEW_UPDATE',
                    title=f"Incident #INC-{reviewed_incident.id:04d} Reviewed ({reviewed_incident.status})",
                    message=(
                        f"Admin '{request.user.username}' updated status from '{old_status}' to "
                        f"'{reviewed_incident.status}'. Admin Note: {note_preview}"
                    ),
                )

            messages.success(request, f"Incident #INC-{incident.id:04d} updated and user notified!")
            return redirect('admin_dashboard')
    else:
        form = AdminReviewForm(instance=incident)

    unread_count = AlertNotification.objects.filter(recipient=request.user, is_read=False).count()
    return render(request, 'incidents/review_incident.html', {
        'incident': incident,
        'form': form,
        'unread_count': unread_count,
    })


@login_required
def mark_notification_read_view(request, alert_id):
    alert = get_object_or_404(AlertNotification, id=alert_id, recipient=request.user)
    alert.is_read = True
    alert.save()
    if is_admin_user(request.user):
        return redirect('review_incident', incident_id=alert.incident.id)
    return redirect('user_dashboard')


@login_required
def mark_all_read_view(request):
    AlertNotification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    messages.success(request, 'All notifications marked as read.')
    return redirect('role_redirect')