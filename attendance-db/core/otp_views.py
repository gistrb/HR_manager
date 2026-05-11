import random
from datetime import timedelta

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import Employee, OTPCode


def _send_otp_email(employee, code):
    from django.core.mail import send_mail
    from django.conf import settings

    subject = f"[HR System] Your login code: {code}"
    body = (
        f"Hello {employee.first_name},\n\n"
        f"Your one-time login code is: {code}\n\n"
        f"This code expires in 5 minutes.\n\n"
        f"HR Management System"
    )
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[employee.email],
            fail_silently=False,
        )
        return True
    except Exception:
        return False


@csrf_exempt
def request_otp(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    import json
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    employee_code = data.get("employee_code", "").strip().upper()
    if not employee_code:
        return JsonResponse({"error": "Employee code required"}, status=400)

    try:
        employee = Employee.objects.get(employee_code=employee_code, is_active=True)
    except Employee.DoesNotExist:
        return JsonResponse({"error": "Employee not found"}, status=404)

    OTPCode.objects.filter(employee=employee, is_used=False).update(is_used=True)

    code = str(random.randint(100000, 999999))
    expires_at = timezone.now() + timedelta(minutes=5)

    OTPCode.objects.create(
        employee=employee,
        code=code,
        expires_at=expires_at,
    )

    email_sent = _send_otp_email(employee, code)

    return JsonResponse({
        "status": "otp_sent",
        "email": employee.email[:3] + "***@" + employee.email.split("@")[1] if "@" in employee.email else "***",
        "message": f"Verification code sent to your email{' (email may be delayed)' if not email_sent else ''}.",
    })


@csrf_exempt
def verify_otp(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    import json
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    employee_code = data.get("employee_code", "").strip().upper()
    otp_code = data.get("code", "").strip()

    if not employee_code or not otp_code:
        return JsonResponse({"error": "Employee code and OTP required"}, status=400)

    try:
        employee = Employee.objects.get(employee_code=employee_code, is_active=True)
    except Employee.DoesNotExist:
        return JsonResponse({"error": "Employee not found"}, status=404)

    otp = OTPCode.objects.filter(
        employee=employee, code=otp_code, is_used=False
    ).order_by("-created_at").first()

    if not otp:
        return JsonResponse({"error": "Invalid or expired code"}, status=400)

    if not otp.is_valid():
        return JsonResponse({"error": "Code has expired. Please request a new one."}, status=400)

    otp.is_used = True
    otp.save()

    return JsonResponse({
        "status": "verified",
        "employee_code": employee.employee_code,
        "name": f"{employee.first_name} {employee.last_name}",
        "role": employee.role,
        "department": employee.department,
        "email": employee.email,
    })
