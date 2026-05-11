from rest_framework import serializers

from .models import AttendanceLog, AuditLog, Employee, Holiday, LeaveBalance, LeaveRequest, Notification


class EmployeeSerializer(serializers.ModelSerializer):
    manager_code = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "employee_code",
            "first_name",
            "last_name",
            "email",
            "department",
            "designation",
            "role",
            "manager",
            "manager_code",
            "is_active",
            "date_joined",
            "created_at",
            "updated_at",
        ]

    def get_manager_code(self, obj):
        return obj.manager.employee_code if obj.manager else None


class AttendanceLogSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)

    class Meta:
        model = AttendanceLog
        fields = [
            "id",
            "employee",
            "employee_code",
            "date",
            "check_in",
            "check_out",
            "status",
            "remarks",
            "created_at",
        ]


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)

    class Meta:
        model = LeaveRequest
        fields = [
            "id",
            "employee",
            "employee_code",
            "leave_type",
            "start_date",
            "end_date",
            "reason",
            "status",
            "created_at",
            "updated_at",
        ]


class LeaveBalanceSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    remaining = serializers.DecimalField(max_digits=5, decimal_places=1, read_only=True)

    class Meta:
        model = LeaveBalance
        fields = [
            "id",
            "employee",
            "employee_code",
            "leave_type",
            "year",
            "total_allocated",
            "used",
            "remaining",
        ]


class NotificationSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="recipient.employee_code", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "recipient",
            "employee_code",
            "notification_type",
            "title",
            "message",
            "is_read",
            "related_leave",
            "created_at",
        ]


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor_employee_code",
            "action",
            "model_name",
            "object_id",
            "object_repr",
            "changes",
            "timestamp",
        ]


class HolidaySerializer(serializers.ModelSerializer):
    class Meta:
        model = Holiday
        fields = ["id", "name", "date", "description", "is_recurring_yearly"]
