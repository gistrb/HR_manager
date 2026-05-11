from django.contrib import admin

from .models import AttendanceLog, AuditLog, Employee, LeaveBalance, LeaveRequest, Notification


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = [
        "employee_code",
        "first_name",
        "last_name",
        "email",
        "department",
        "designation",
        "role",
        "manager",
        "is_active",
        "date_joined",
    ]
    list_filter = ["department", "designation", "role", "is_active"]
    search_fields = ["employee_code", "first_name", "last_name", "email"]
    autocomplete_fields = ["manager"]


@admin.register(AttendanceLog)
class AttendanceLogAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "employee",
        "date",
        "check_in",
        "check_out",
        "status",
    ]
    list_filter = ["status", "date"]
    search_fields = ["employee__employee_code", "employee__first_name", "employee__last_name"]


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "employee",
        "leave_type",
        "start_date",
        "end_date",
        "status",
        "created_at",
    ]
    list_filter = ["leave_type", "status", "start_date"]
    search_fields = ["employee__employee_code", "employee__first_name", "employee__last_name"]


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = [
        "employee",
        "leave_type",
        "year",
        "total_allocated",
        "used",
        "remaining",
    ]
    list_filter = ["leave_type", "year"]
    search_fields = ["employee__employee_code"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "recipient",
        "notification_type",
        "title",
        "is_read",
        "created_at",
    ]
    list_filter = ["notification_type", "is_read"]
    search_fields = ["recipient__employee_code", "title"]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "actor_employee_code",
        "action",
        "model_name",
        "object_id",
        "object_repr",
        "timestamp",
    ]
    list_filter = ["action", "model_name", "timestamp"]
    search_fields = ["actor_employee_code", "object_repr"]
    readonly_fields = [
        "actor_employee_code",
        "action",
        "model_name",
        "object_id",
        "object_repr",
        "changes",
        "timestamp",
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
