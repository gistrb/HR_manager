from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from .models import Employee


def get_employee_by_code(employee_code: str) -> Employee:
    return get_object_or_404(Employee, employee_code=employee_code)


def require_role(employee: Employee, allowed_roles: list[str]) -> None:
    if employee.role not in allowed_roles:
        raise PermissionDenied(
            f"Role '{employee.role}' is not authorized. Required: {allowed_roles}"
        )


def require_manager_of(manager: Employee, subordinate: Employee) -> None:
    if subordinate.manager_id != manager.id:
        raise PermissionDenied(
            f"{manager.employee_code} is not the manager of {subordinate.employee_code}"
        )


def require_admin_or_manager(actor: Employee) -> None:
    require_role(actor, ["admin", "manager"])


def require_admin(actor: Employee) -> None:
    require_role(actor, ["admin"])
