from datetime import date

from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .current_user import get_actor
from .email_service import (
    create_in_app_notification,
    notify_leave_approved,
    notify_leave_rejected,
    notify_leave_submitted,
)
from .models import AttendanceLog, Employee, LeaveBalance, LeaveRequest, Notification
from .permissions import (
    get_employee_by_code,
    require_admin_or_manager,
    require_manager_of,
)
from .serializers import (
    AttendanceLogSerializer,
    EmployeeSerializer,
    LeaveBalanceSerializer,
    LeaveRequestSerializer,
    NotificationSerializer,
)


class EmployeeDetailView(APIView):
    """GET /api/internal/employee/<employee_code>/"""

    def get(self, request, employee_code):
        employee = get_object_or_404(Employee, employee_code=employee_code)
        serializer = EmployeeSerializer(employee)
        return Response(serializer.data)


class EmployeeAttendanceView(APIView):
    """GET /api/internal/employee/<employee_code>/attendance/"""

    def get(self, request, employee_code):
        employee = get_object_or_404(Employee, employee_code=employee_code)
        logs = AttendanceLog.objects.filter(employee=employee).order_by("-date")
        serializer = AttendanceLogSerializer(logs, many=True)
        return Response(
            {
                "employee_code": employee.employee_code,
                "name": f"{employee.first_name} {employee.last_name}",
                "department": employee.department,
                "attendance_records": serializer.data,
            }
        )


class AttendanceSummaryView(APIView):
    """GET /api/internal/employee/<employee_code>/attendance/summary/?month=2026-05"""

    def get(self, request, employee_code):
        employee = get_object_or_404(Employee, employee_code=employee_code)
        month_str = request.query_params.get("month")

        logs = AttendanceLog.objects.filter(employee=employee).order_by("-date")
        if month_str:
            try:
                year, month = map(int, month_str.split("-"))
                logs = logs.filter(date__year=year, date__month=month)
            except (ValueError, TypeError):
                pass

        if not logs.exists():
            return Response(
                {
                    "employee_code": employee.employee_code,
                    "name": f"{employee.first_name} {employee.last_name}",
                    "month": month_str,
                    "summary": {"total": 0},
                }
            )

        status_counts = dict(
            logs.values("status").annotate(count=Count("status")).values_list("status", "count")
        )

        return Response(
            {
                "employee_code": employee.employee_code,
                "name": f"{employee.first_name} {employee.last_name}",
                "department": employee.department,
                "month": month_str,
                "summary": {
                    "total": logs.count(),
                    "present": status_counts.get("present", 0),
                    "absent": status_counts.get("absent", 0),
                    "late": status_counts.get("late", 0),
                    "half_day": status_counts.get("half_day", 0),
                    "on_leave": status_counts.get("on_leave", 0),
                },
            }
        )


class EmployeeLeaveListView(APIView):
    """GET /api/internal/employee/<employee_code>/leave/"""

    def get(self, request, employee_code):
        employee = get_object_or_404(Employee, employee_code=employee_code)
        leaves = LeaveRequest.objects.filter(employee=employee).order_by("-created_at")
        serializer = LeaveRequestSerializer(leaves, many=True)
        return Response(
            {
                "employee_code": employee.employee_code,
                "name": f"{employee.first_name} {employee.last_name}",
                "leave_requests": serializer.data,
            }
        )


class SubmitLeaveRequestView(APIView):
    """POST /api/internal/employee/<employee_code>/leave/submit/"""

    def post(self, request, employee_code):
        employee = get_object_or_404(Employee, employee_code=employee_code)

        serializer = LeaveRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        leave_type = serializer.validated_data["leave_type"]
        start_date = serializer.validated_data["start_date"]
        end_date = serializer.validated_data["end_date"]
        days = (end_date - start_date).days + 1

        if leave_type != "unpaid":
            current_year = start_date.year
            balance = LeaveBalance.objects.filter(
                employee=employee, leave_type=leave_type, year=current_year
            ).first()

            if not balance or balance.remaining < days:
                available = balance.remaining if balance else 0
                return Response(
                    {
                        "error": "Insufficient leave balance",
                        "requested_days": days,
                        "available_days": available,
                        "leave_type": leave_type,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if not employee.manager:
            return Response(
                {
                    "error": "Cannot submit leave: no manager assigned. "
                    "Please contact HR to assign a manager."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        leave = serializer.save(employee=employee)

        notify_leave_submitted(leave, employee.manager)

        return Response(
            {
                "status": "submitted",
                "leave_id": leave.id,
                "leave_type": leave.leave_type,
                "start_date": str(leave.start_date),
                "end_date": str(leave.end_date),
                "approval_status": leave.status,
                "message": f"Leave request submitted. Pending approval from {employee.manager.employee_code}.",
            },
            status=status.HTTP_201_CREATED,
        )


class ApproveLeaveView(APIView):
    """POST /api/internal/leave/<leave_id>/approve/"""

    def post(self, request, leave_id):
        actor_code = get_actor()
        actor = get_employee_by_code(actor_code)
        require_admin_or_manager(actor)

        leave = get_object_or_404(LeaveRequest, id=leave_id)

        if actor.role != "admin":
            require_manager_of(actor, leave.employee)

        if leave.status != "pending":
            return Response(
                {"error": f"Cannot approve a {leave.status} leave request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        leave._old_status = leave.status
        leave.status = "approved"
        leave.save(update_fields=["status"])

        if leave.leave_type != "unpaid":
            days = (leave.end_date - leave.start_date).days + 1
            current_year = leave.start_date.year
            balance = LeaveBalance.objects.filter(
                employee=leave.employee, leave_type=leave.leave_type, year=current_year
            ).first()
            if balance:
                balance.used += days
                balance.save(update_fields=["used"])

        notify_leave_approved(leave)

        return Response(
            {
                "status": "approved",
                "leave_id": leave.id,
                "message": f"Leave request #{leave.id} has been approved.",
            }
        )


class RejectLeaveView(APIView):
    """POST /api/internal/leave/<leave_id>/reject/"""

    def post(self, request, leave_id):
        actor_code = get_actor()
        actor = get_employee_by_code(actor_code)
        require_admin_or_manager(actor)

        leave = get_object_or_404(LeaveRequest, id=leave_id)

        if actor.role != "admin":
            require_manager_of(actor, leave.employee)

        if leave.status != "pending":
            return Response(
                {"error": f"Cannot reject a {leave.status} leave request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reason = request.data.get("reason", "")

        leave._old_status = leave.status
        leave.status = "rejected"
        leave.save(update_fields=["status"])

        notify_leave_rejected(leave, reason)

        return Response(
            {
                "status": "rejected",
                "leave_id": leave.id,
                "message": f"Leave request #{leave.id} has been rejected.",
            }
        )


class CancelLeaveView(APIView):
    """DELETE /api/internal/employee/<employee_code>/leave/<leave_id>/"""

    def delete(self, request, employee_code, leave_id):
        employee = get_object_or_404(Employee, employee_code=employee_code)
        leave = get_object_or_404(LeaveRequest, id=leave_id, employee=employee)

        if leave.status != "pending":
            return Response(
                {"error": f"Cannot cancel a {leave.status} leave request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        leave.delete()
        return Response(
            {
                "status": "cancelled",
                "leave_id": leave_id,
                "message": f"Leave request #{leave_id} has been cancelled.",
            }
        )


class LeaveBalanceView(APIView):
    """GET /api/internal/employee/<employee_code>/leave-balance/?year=2026"""

    def get(self, request, employee_code):
        employee = get_employee_by_code(employee_code)

        year_str = request.query_params.get("year")
        balances = LeaveBalance.objects.filter(employee=employee)
        if year_str:
            try:
                balances = balances.filter(year=int(year_str))
            except (ValueError, TypeError):
                pass

        serializer = LeaveBalanceSerializer(balances, many=True)
        return Response(
            {
                "employee_code": employee.employee_code,
                "name": f"{employee.first_name} {employee.last_name}",
                "balances": serializer.data,
            }
        )


class TeamLeaveListView(APIView):
    """GET /api/internal/employee/<employee_code>/team-leaves/"""

    def get(self, request, employee_code):
        actor = get_employee_by_code(employee_code)
        require_admin_or_manager(actor)

        if actor.role == "admin":
            pending = LeaveRequest.objects.filter(status="pending").select_related("employee")
        else:
            pending = LeaveRequest.objects.filter(
                employee__manager=actor, status="pending"
            ).select_related("employee")

        pending = pending.order_by("-created_at")

        data = [
            {
                "id": leave.id,
                "employee_code": leave.employee.employee_code,
                "employee_name": f"{leave.employee.first_name} {leave.employee.last_name}",
                "leave_type": leave.leave_type,
                "start_date": str(leave.start_date),
                "end_date": str(leave.end_date),
                "reason": leave.reason,
                "status": leave.status,
                "created_at": str(leave.created_at),
            }
            for leave in pending
        ]

        return Response(
            {
                "manager_code": actor.employee_code,
                "pending_count": len(data),
                "pending_leaves": data,
            }
        )


class NotificationListView(APIView):
    """GET /api/internal/employee/<employee_code>/notifications/?unread_only=true"""

    def get(self, request, employee_code):
        employee = get_employee_by_code(employee_code)

        notifications = Notification.objects.filter(recipient=employee)
        if request.query_params.get("unread_only", "").lower() in ("true", "1", "yes"):
            notifications = notifications.filter(is_read=False)

        notifications = notifications.order_by("-created_at")
        serializer = NotificationSerializer(notifications, many=True)
        return Response(
            {
                "employee_code": employee.employee_code,
                "total": notifications.count(),
                "notifications": serializer.data,
            }
        )


class NotificationReadView(APIView):
    """POST /api/internal/employee/<employee_code>/notifications/<notification_id>/read/"""

    def post(self, request, employee_code, notification_id):
        employee = get_employee_by_code(employee_code)
        notification = get_object_or_404(
            Notification, id=notification_id, recipient=employee
        )
        notification.is_read = True
        notification.save(update_fields=["is_read"])

        return Response(
            {
                "status": "read",
                "notification_id": notification.id,
            }
        )


class ManagerListView(APIView):
    """GET /api/internal/managers/"""

    def get(self, request):
        managers = Employee.objects.filter(role="manager", is_active=True).order_by(
            "employee_code"
        )
        data = [
            {
                "employee_code": m.employee_code,
                "name": f"{m.first_name} {m.last_name}",
                "department": m.department,
                "email": m.email,
            }
            for m in managers
        ]
        return Response({"managers": data})
