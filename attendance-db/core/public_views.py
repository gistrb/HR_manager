from datetime import date, timedelta

from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .current_user import get_actor, set_actor
from .email_service import notify_leave_approved, notify_leave_rejected, notify_leave_submitted
from .models import AttendanceLog, AuditLog, Employee, Holiday, LeaveBalance, LeaveRequest, Notification
from .permissions import get_employee_by_code, require_admin_or_manager, require_manager_of
from .serializers import (
    AttendanceLogSerializer,
    AuditLogSerializer,
    EmployeeSerializer,
    LeaveBalanceSerializer,
    LeaveRequestSerializer,
    NotificationSerializer,
    HolidaySerializer,
)


def _get_actor_employee(request):
    code = request.headers.get("X-Employee-Code", "")
    if not code:
        return None
    set_actor(code)
    return get_employee_by_code(code)


class EmployeeViewSet(viewsets.ViewSet):
    def list(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        qs = Employee.objects.all()
        dept = request.query_params.get("department")
        role = request.query_params.get("role")
        active = request.query_params.get("is_active")
        search = request.query_params.get("search")

        if actor.role == "employee":
            qs = qs.filter(department=actor.department)

        if dept:
            qs = qs.filter(department__iexact=dept)
        if role:
            qs = qs.filter(role=role)
        if active:
            qs = qs.filter(is_active=active.lower() == "true")
        if search:
            qs = qs.filter(
                Q(employee_code__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
            )

        serializer = EmployeeSerializer(qs, many=True)
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        employee = get_object_or_404(Employee, employee_code=pk)
        serializer = EmployeeSerializer(employee)
        return Response(serializer.data)

    def create(self, request):
        actor = _get_actor_employee(request)
        if not actor or actor.role != "admin":
            return Response({"error": "Admin required"}, status=403)

        serializer = EmployeeSerializer(data=request.data)
        if serializer.is_valid():
            emp = serializer.save()
            return Response(EmployeeSerializer(emp).data, status=201)
        return Response(serializer.errors, status=400)

    def update(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor or actor.role != "admin":
            return Response({"error": "Admin required"}, status=403)

        employee = get_object_or_404(Employee, employee_code=pk)
        serializer = EmployeeSerializer(employee, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)

    def destroy(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor or actor.role != "admin":
            return Response({"error": "Admin required"}, status=403)

        employee = get_object_or_404(Employee, employee_code=pk)
        employee.is_active = False
        employee.save()
        return Response({"status": "deactivated"})

    @action(detail=False, methods=["get"])
    def departments(self, request):
        depts = Employee.objects.values_list("department", flat=True).distinct()
        return Response(sorted(depts))


class AttendanceViewSet(viewsets.ViewSet):
    def list(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        code = request.query_params.get("employee_code")
        month = request.query_params.get("month")
        status_filter = request.query_params.get("status")

        if actor.role in ("admin", "manager"):
            if code:
                qs = AttendanceLog.objects.filter(employee__employee_code=code)
            elif actor.role == "admin":
                qs = AttendanceLog.objects.all()
            else:
                qs = AttendanceLog.objects.filter(employee__manager=actor)
        else:
            qs = AttendanceLog.objects.filter(employee=actor)

        if month:
            try:
                y, m = map(int, month.split("-"))
                qs = qs.filter(date__year=y, date__month=m)
            except (ValueError, TypeError):
                pass

        if status_filter:
            qs = qs.filter(status=status_filter)

        qs = qs.select_related("employee").order_by("-date", "-check_in")
        serializer = AttendanceLogSerializer(qs, many=True)
        return Response(serializer.data)

    def create(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        employee_code = request.data.get("employee_code", actor.employee_code)
        if actor.role == "employee" and employee_code != actor.employee_code:
            return Response({"error": "Can only record your own attendance"}, status=403)

        employee = get_employee_by_code(employee_code)

        attendance_date = request.data.get("date", str(date.today()))
        existing = AttendanceLog.objects.filter(employee=employee, date=attendance_date).first()

        data = {**request.data, "employee": employee.id}
        if existing:
            serializer = AttendanceLogSerializer(existing, data=data, partial=True)
        else:
            serializer = AttendanceLogSerializer(data=data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201 if not existing else 200)
        return Response(serializer.errors, status=400)

    @action(detail=False, methods=["get"])
    def today(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        today = date.today()
        if actor.role in ("admin", "manager"):
            if actor.role == "admin":
                qs = AttendanceLog.objects.filter(date=today)
            else:
                qs = AttendanceLog.objects.filter(
                    date=today, employee__manager=actor
                ) | AttendanceLog.objects.filter(date=today, employee=actor)
        else:
            qs = AttendanceLog.objects.filter(date=today, employee=actor)

        qs = qs.select_related("employee")
        serializer = AttendanceLogSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["post"])
    def checkin(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        today = date.today()
        log, _ = AttendanceLog.objects.get_or_create(
            employee=actor, date=today,
            defaults={"status": "present", "remarks": ""}
        )
        data = {
            "employee": actor.id,
            "date": str(today),
            "check_in": str(date.today()),
            "status": log.status,
        }
        serializer = AttendanceLogSerializer(log, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)

    @action(detail=False, methods=["post"])
    def checkout(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        today = date.today()
        log = get_object_or_404(AttendanceLog, employee=actor, date=today)
        data = {"employee": actor.id, "date": str(today), "check_out": str(date.today())}
        serializer = AttendanceLogSerializer(log, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)


class LeaveViewSet(viewsets.ViewSet):
    def list(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        status_filter = request.query_params.get("status")
        employee_code = request.query_params.get("employee_code")

        if actor.role in ("admin", "manager"):
            if employee_code:
                qs = LeaveRequest.objects.filter(employee__employee_code=employee_code)
            elif actor.role == "admin":
                qs = LeaveRequest.objects.all()
            else:
                qs = LeaveRequest.objects.filter(
                    Q(employee__manager=actor) | Q(employee=actor)
                )
        else:
            qs = LeaveRequest.objects.filter(employee=actor)

        if status_filter:
            qs = qs.filter(status=status_filter)

        qs = qs.select_related("employee").order_by("-created_at")
        serializer = LeaveRequestSerializer(qs, many=True)
        return Response(serializer.data)

    def create(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        employee_code = request.data.get("employee_code", actor.employee_code)
        if actor.role == "employee" and employee_code != actor.employee_code:
            return Response({"error": "Can only submit leave for yourself"}, status=403)

        employee = get_employee_by_code(employee_code)

        leave_type = request.data.get("leave_type")
        start_date = request.data.get("start_date")
        end_date = request.data.get("end_date")
        days = (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days + 1

        if leave_type != "unpaid":
            current_year = date.fromisoformat(start_date).year
            balance = LeaveBalance.objects.filter(
                employee=employee, leave_type=leave_type, year=current_year
            ).first()
            if not balance or balance.remaining < days:
                return Response(
                    {"error": f"Insufficient balance. {leave_type}: {balance.remaining if balance else 0} days remaining"},
                    status=400,
                )

        if not employee.manager:
            return Response({"error": "No manager assigned"}, status=400)

        leave = LeaveRequest.objects.create(
            employee=employee,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=request.data.get("reason", ""),
            status="pending",
        )

        notify_leave_submitted(leave, employee.manager)

        return Response(
            {
                "status": "submitted",
                "leave_id": leave.id,
                "leave_type": leave.leave_type,
                "start_date": str(leave.start_date),
                "end_date": str(leave.end_date),
                "approval_status": leave.status,
            },
            status=201,
        )

    def update(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        leave = get_object_or_404(LeaveRequest, id=pk)
        if leave.employee != actor:
            return Response({"error": "Can only edit your own leave"}, status=403)
        if leave.status != "pending":
            return Response({"error": "Can only edit pending leaves"}, status=400)

        for field in ("leave_type", "start_date", "end_date", "reason"):
            if field in request.data:
                setattr(leave, field, request.data[field])
        leave.save()
        return Response(LeaveRequestSerializer(leave).data)

    def destroy(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        leave = get_object_or_404(LeaveRequest, id=pk)
        if leave.employee != actor and actor.role not in ("admin", "manager"):
            return Response({"error": "Not authorized"}, status=403)
        if leave.status != "pending":
            return Response({"error": "Can only cancel pending leaves"}, status=400)

        leave.delete()
        return Response({"status": "cancelled"})

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)
        require_admin_or_manager(actor)

        leave = get_object_or_404(LeaveRequest, id=pk)
        if actor.role != "admin":
            require_manager_of(actor, leave.employee)
        if leave.status != "pending":
            return Response({"error": f"Cannot approve a {leave.status} leave"}, status=400)

        leave._old_status = leave.status
        leave.status = "approved"
        leave.save(update_fields=["status"])

        if leave.leave_type != "unpaid":
            days = (leave.end_date - leave.start_date).days + 1
            balance = LeaveBalance.objects.filter(
                employee=leave.employee, leave_type=leave.leave_type, year=leave.start_date.year
            ).first()
            if balance:
                balance.used += days
                balance.save(update_fields=["used"])

        notify_leave_approved(leave)
        return Response({"status": "approved", "leave_id": leave.id})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)
        require_admin_or_manager(actor)

        leave = get_object_or_404(LeaveRequest, id=pk)
        if actor.role != "admin":
            require_manager_of(actor, leave.employee)
        if leave.status != "pending":
            return Response({"error": f"Cannot reject a {leave.status} leave"}, status=400)

        reason = request.data.get("reason", "")
        leave._old_status = leave.status
        leave.status = "rejected"
        leave.save(update_fields=["status"])

        notify_leave_rejected(leave, reason)
        return Response({"status": "rejected", "leave_id": leave.id})


class BalanceViewSet(viewsets.ViewSet):
    def list(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        code = request.query_params.get("employee_code", actor.employee_code)
        employee = get_employee_by_code(code)

        year = request.query_params.get("year")
        qs = LeaveBalance.objects.filter(employee=employee)
        if year:
            qs = qs.filter(year=int(year))

        serializer = LeaveBalanceSerializer(qs, many=True)
        return Response(serializer.data)


class NotificationViewSet(viewsets.ViewSet):
    def list(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        unread = request.query_params.get("unread_only", "false").lower() == "true"
        qs = Notification.objects.filter(recipient=actor)
        if unread:
            qs = qs.filter(is_read=False)

        qs = qs.order_by("-created_at")
        serializer = NotificationSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        notification = get_object_or_404(Notification, id=pk, recipient=actor)
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response({"status": "read"})

    @action(detail=False, methods=["post"])
    def read_all(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        Notification.objects.filter(recipient=actor, is_read=False).update(is_read=True)
        return Response({"status": "all_read"})


class DashboardViewSet(viewsets.ViewSet):
    def list(self, request):
        actor = _get_actor_employee(request)
        if not actor:
            return Response({"error": "X-Employee-Code header required"}, status=401)

        today = date.today()
        total_employees = Employee.objects.filter(is_active=True).count()

        if actor.role == "admin":
            present_today = AttendanceLog.objects.filter(date=today, status="present").count()
            pending_leaves = LeaveRequest.objects.filter(status="pending").count()
            absent_today = AttendanceLog.objects.filter(date=today, status="absent").count()
            late_today = AttendanceLog.objects.filter(date=today, status="late").count()

            attendance_last_7 = []
            for i in range(6, -1, -1):
                d = today - timedelta(days=i)
                present = AttendanceLog.objects.filter(date=d, status="present").count()
                absent = AttendanceLog.objects.filter(date=d, status="absent").count()
                late = AttendanceLog.objects.filter(date=d, status="late").count()
                attendance_last_7.append({
                    "date": str(d),
                    "present": present,
                    "absent": absent,
                    "late": late,
                })

            leave_by_type = dict(
                LeaveRequest.objects.filter(status="approved")
                .values("leave_type")
                .annotate(count=Count("id"))
                .values_list("leave_type", "count")
            )

            recent_audit = list(
                AuditLog.objects.order_by("-timestamp")[:10].values(
                    "actor_employee_code", "action", "object_repr", "timestamp"
                )
            )
        elif actor.role == "manager":
            team = Employee.objects.filter(manager=actor)
            present_today = AttendanceLog.objects.filter(date=today, status="present", employee__in=team).count()
            pending_leaves = LeaveRequest.objects.filter(status="pending", employee__in=team).count()
            absent_today = AttendanceLog.objects.filter(date=today, status="absent", employee__in=team).count()
            late_today = AttendanceLog.objects.filter(date=today, status="late", employee__in=team).count()
            attendance_last_7 = []
            leave_by_type = {}
            recent_audit = list(
                AuditLog.objects.filter(
                    actor_employee_code__in=team.values_list("employee_code", flat=True)
                ).order_by("-timestamp")[:10].values(
                    "actor_employee_code", "action", "object_repr", "timestamp"
                )
            )
        else:
            present_today = AttendanceLog.objects.filter(date=today, status="present", employee=actor).count()
            pending_leaves = LeaveRequest.objects.filter(status="pending", employee=actor).count()
            absent_today = 0
            late_today = 0
            attendance_last_7 = []
            leave_by_type = {}
            recent_audit = list(
                AuditLog.objects.filter(actor_employee_code=actor.employee_code)
                .order_by("-timestamp")[:10].values(
                    "actor_employee_code", "action", "object_repr", "timestamp"
                )
            )

        my_balance = LeaveBalance.objects.filter(employee=actor).values(
            "leave_type", "total_allocated", "used"
        )

        return Response({
            "total_employees": total_employees,
            "present_today": present_today,
            "pending_leaves": pending_leaves,
            "absent_today": absent_today,
            "late_today": late_today,
            "attendance_last_7": attendance_last_7,
            "leave_by_type": leave_by_type,
            "my_balance": [
                {"type": b["leave_type"], "total": float(b["total_allocated"]), "used": float(b["used"]), "remaining": float(b["total_allocated"] - b["used"])}
                for b in my_balance
            ],
            "recent_activity": recent_audit,
        })


class AuditLogViewSet(viewsets.ViewSet):
    def list(self, request):
        actor = _get_actor_employee(request)
        if not actor or actor.role != "admin":
            return Response({"error": "Admin required"}, status=403)

        qs = AuditLog.objects.all()
        action_filter = request.query_params.get("action")
        model_filter = request.query_params.get("model")

        if action_filter:
            qs = qs.filter(action=action_filter)
        if model_filter:
            qs = qs.filter(model_name=model_filter)

        qs = qs.order_by("-timestamp")[:100]
        serializer = AuditLogSerializer(qs, many=True)
        return Response(serializer.data)


class HolidayViewSet(viewsets.ViewSet):
    def list(self, request):
        year = request.query_params.get("year")
        qs = Holiday.objects.all()
        if year:
            qs = qs.filter(date__year=int(year))
        serializer = HolidaySerializer(qs, many=True)
        return Response(serializer.data)

    def create(self, request):
        actor = _get_actor_employee(request)
        if not actor or actor.role != "admin":
            return Response({"error": "Admin required"}, status=403)
        serializer = HolidaySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

    def destroy(self, request, pk=None):
        actor = _get_actor_employee(request)
        if not actor or actor.role != "admin":
            return Response({"error": "Admin required"}, status=403)
        holiday = get_object_or_404(Holiday, id=pk)
        holiday.delete()
        return Response({"status": "deleted"})


class ExportViewSet(viewsets.ViewSet):
    def list(self, request):
        return export_data(request)


def export_data(request):
    actor_code = request.GET.get("employee_code") or request.headers.get("X-Employee-Code", "")
    if not actor_code:
        return Response({"error": "X-Employee-Code header required"}, status=401)

    try:
        actor = Employee.objects.get(employee_code=actor_code)
    except Employee.DoesNotExist:
        return Response({"error": "Employee not found"}, status=404)

    export_type = request.GET.get("type", "attendance")
    import io
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active

    if export_type == "leave":
        ws.title = "Leave Report"
        ws.append(["Employee Code", "Name", "Type", "Start", "End", "Status", "Reason"])

        if actor.role == "admin":
            qs = LeaveRequest.objects.select_related("employee").all()
        elif actor.role == "manager":
            qs = LeaveRequest.objects.select_related("employee").filter(employee__manager=actor)
        else:
            qs = LeaveRequest.objects.select_related("employee").filter(employee=actor)

        for l in qs:
            ws.append([
                l.employee.employee_code,
                f"{l.employee.first_name} {l.employee.last_name}",
                l.leave_type, str(l.start_date), str(l.end_date),
                l.status, l.reason,
            ])
    else:
        ws.title = "Attendance Report"
        month = request.GET.get("month", date.today().strftime("%Y-%m"))
        ws.append(["Employee Code", "Name", "Date", "Status", "Check In", "Check Out"])

        if actor.role == "admin":
            qs = AttendanceLog.objects.select_related("employee").all()
        elif actor.role == "manager":
            qs = AttendanceLog.objects.select_related("employee").filter(employee__manager=actor)
        else:
            qs = AttendanceLog.objects.select_related("employee").filter(employee=actor)

        try:
            y, m = map(int, month.split("-"))
            qs = qs.filter(date__year=y, date__month=m)
        except (ValueError, TypeError):
            pass

        for a in qs.order_by("date"):
            ws.append([
                a.employee.employee_code,
                f"{a.employee.first_name} {a.employee.last_name}",
                str(a.date), a.status,
                a.check_in.strftime("%H:%M") if a.check_in else "",
                a.check_out.strftime("%H:%M") if a.check_out else "",
            ])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f"attachment; filename={export_type}_report.xlsx"
    return response
