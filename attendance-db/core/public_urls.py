from django.urls import path

from .otp_views import request_otp, verify_otp
from .public_views import (
    AttendanceViewSet,
    AuditLogViewSet,
    BalanceViewSet,
    DashboardViewSet,
    EmployeeViewSet,
    HolidayViewSet,
    LeaveViewSet,
    NotificationViewSet,
    export_data,
)

employees = EmployeeViewSet.as_view({"get": "list", "post": "create"})
employee_detail = EmployeeViewSet.as_view({"get": "retrieve", "put": "update", "delete": "destroy"})

attendance = AttendanceViewSet.as_view({"get": "list", "post": "create"})

leaves = LeaveViewSet.as_view({"get": "list", "post": "create"})
leave_detail = LeaveViewSet.as_view({"get": "retrieve", "put": "update", "delete": "destroy"})

balances = BalanceViewSet.as_view({"get": "list"})
notifications = NotificationViewSet.as_view({"get": "list"})
dashboard = DashboardViewSet.as_view({"get": "list"})
audit_logs = AuditLogViewSet.as_view({"get": "list"})

urlpatterns = [
    path("employees/", employees, name="public-employees"),
    path("employees/departments/", EmployeeViewSet.as_view({"get": "departments"}), name="public-departments"),
    path("employees/<str:pk>/", employee_detail, name="public-employee-detail"),

    path("attendance/", attendance, name="public-attendance"),
    path("attendance/today/", AttendanceViewSet.as_view({"get": "today"}), name="public-attendance-today"),
    path("attendance/checkin/", AttendanceViewSet.as_view({"post": "checkin"}), name="public-checkin"),
    path("attendance/checkout/", AttendanceViewSet.as_view({"post": "checkout"}), name="public-checkout"),

    path("leaves/", leaves, name="public-leaves"),
    path("leaves/<int:pk>/", leave_detail, name="public-leave-detail"),
    path("leaves/<int:pk>/approve/", LeaveViewSet.as_view({"post": "approve"}), name="public-leave-approve"),
    path("leaves/<int:pk>/reject/", LeaveViewSet.as_view({"post": "reject"}), name="public-leave-reject"),

    path("balances/", balances, name="public-balances"),

    path("notifications/", notifications, name="public-notifications"),
    path("notifications/read-all/", NotificationViewSet.as_view({"post": "read_all"}), name="public-notifications-read-all"),
    path("notifications/<int:pk>/read/", NotificationViewSet.as_view({"post": "read"}), name="public-notification-read"),

    path("dashboard/", dashboard, name="public-dashboard"),

    path("audit-logs/", audit_logs, name="public-audit-logs"),

    path("holidays/", HolidayViewSet.as_view({"get": "list", "post": "create"}), name="public-holidays"),
    path("holidays/<int:pk>/", HolidayViewSet.as_view({"delete": "destroy"}), name="public-holiday-delete"),

    path("export/", export_data, name="public-export"),

    path("auth/request-otp/", request_otp, name="auth-request-otp"),
    path("auth/verify-otp/", verify_otp, name="auth-verify-otp"),
]
