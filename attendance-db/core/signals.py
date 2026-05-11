from datetime import date

from django.conf import settings
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .current_user import get_actor
from .models import AuditLog, Employee, LeaveBalance, LeaveRequest


@receiver(post_save, sender=LeaveRequest)
def audit_leave_save(sender, instance, created, **kwargs):
    actor = get_actor()

    if created:
        AuditLog.objects.create(
            actor_employee_code=actor,
            action="CREATE",
            model_name="LeaveRequest",
            object_id=instance.id,
            object_repr=str(instance),
            changes={
                "leave_type": instance.leave_type,
                "start_date": str(instance.start_date),
                "end_date": str(instance.end_date),
                "reason": instance.reason,
                "status": instance.status,
            },
        )
        return

    if not hasattr(instance, "_old_status"):
        return

    old_status = instance._old_status
    new_status = instance.status

    if old_status == new_status:
        return

    action_map = {
        "approved": "APPROVE",
        "rejected": "REJECT",
    }
    action = action_map.get(new_status)
    if not action:
        return

    AuditLog.objects.create(
        actor_employee_code=actor,
        action=action,
        model_name="LeaveRequest",
        object_id=instance.id,
        object_repr=str(instance),
        changes={
            "status": {"old": old_status, "new": new_status},
        },
    )


@receiver(post_delete, sender=LeaveRequest)
def audit_leave_delete(sender, instance, **kwargs):
    actor = get_actor()
    AuditLog.objects.create(
        actor_employee_code=actor,
        action="CANCEL",
        model_name="LeaveRequest",
        object_id=instance.id,
        object_repr=str(instance),
        changes={"deleted": True},
    )


@receiver(post_save, sender=Employee)
def create_leave_balances(sender, instance, created, **kwargs):
    if not created:
        return

    current_year = date.today().year
    defaults = getattr(settings, "DEFAULT_LEAVE_ALLOCATIONS", {})

    for leave_type, total in defaults.items():
        LeaveBalance.objects.get_or_create(
            employee=instance,
            leave_type=leave_type,
            year=current_year,
            defaults={"total_allocated": total, "used": 0},
        )
