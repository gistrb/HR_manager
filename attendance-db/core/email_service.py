import logging

from django.conf import settings
from django.core.mail import send_mail

from .models import Employee, LeaveRequest, Notification

logger = logging.getLogger(__name__)


def _send_email(subject: str, body: str, recipient_email: str) -> bool:
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        return True
    except Exception as exc:
        logger.warning(f"Failed to send email to {recipient_email}: {exc}")
        return False


def create_in_app_notification(
    recipient: Employee,
    notification_type: str,
    title: str,
    message: str,
    related_leave: LeaveRequest | None = None,
) -> Notification:
    return Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        related_leave=related_leave,
    )


def notify_leave_submitted(leave: LeaveRequest, manager: Employee) -> None:
    title = f"New Leave Request from {leave.employee.first_name} {leave.employee.last_name}"
    msg = (
        f"{leave.employee.employee_code} ({leave.employee.first_name} {leave.employee.last_name}) "
        f"has requested {leave.leave_type} leave from {leave.start_date} to {leave.end_date}.\n"
        f"Reason: {leave.reason}\n\n"
        f"Please approve or reject via the HR chat system."
    )

    create_in_app_notification(
        recipient=manager,
        notification_type="leave_submitted",
        title=title,
        message=msg,
        related_leave=leave,
    )

    _send_email(
        subject=f"[HR System] {title}",
        body=msg,
        recipient_email=manager.email,
    )


def notify_leave_approved(leave: LeaveRequest) -> None:
    title = f"Leave Approved: {leave.leave_type} ({leave.start_date} to {leave.end_date})"
    msg = (
        f"Your {leave.leave_type} leave request from {leave.start_date} to "
        f"{leave.end_date} has been approved.\n\nReason: {leave.reason}"
    )

    create_in_app_notification(
        recipient=leave.employee,
        notification_type="leave_approved",
        title=title,
        message=msg,
        related_leave=leave,
    )

    _send_email(
        subject=f"[HR System] {title}",
        body=msg,
        recipient_email=leave.employee.email,
    )


def notify_leave_rejected(leave: LeaveRequest, reason: str = "") -> None:
    title = f"Leave Rejected: {leave.leave_type} ({leave.start_date} to {leave.end_date})"
    msg = (
        f"Your {leave.leave_type} leave request from {leave.start_date} to "
        f"{leave.end_date} has been rejected."
    )
    if reason:
        msg += f"\n\nReason: {reason}"

    create_in_app_notification(
        recipient=leave.employee,
        notification_type="leave_rejected",
        title=title,
        message=msg,
        related_leave=leave,
    )

    _send_email(
        subject=f"[HR System] {title}",
        body=msg,
        recipient_email=leave.employee.email,
    )
