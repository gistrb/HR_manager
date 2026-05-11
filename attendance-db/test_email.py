import os, sys, django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from core.models import Employee, LeaveRequest
from core.email_service import notify_leave_submitted
from datetime import date

emp = Employee.objects.get(employee_code="EMP001")
mgr = Employee.objects.get(employee_code="MGR001")
print(f"EMP001: {emp.email}")
print(f"MGR001: {mgr.email}")
print(f"Manager of EMP001: {emp.manager}")

leave = LeaveRequest.objects.create(
    employee=emp, leave_type="sick",
    start_date="2026-05-15", end_date="2026-05-16",
    reason="Test email", status="pending",
)
print(f"Created leave #{leave.id}")

try:
    notify_leave_submitted(leave, mgr)
    print("SUCCESS: Email sent to manager!")
except Exception as e:
    print(f"FAILED: {e}")
