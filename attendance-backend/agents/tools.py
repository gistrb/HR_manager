import json

import httpx
from langchain.tools import tool

from services.django_client import fetch_from_django, fetch_with_actor


def _format_error(operation: str, exc: Exception) -> str:
    status_msg = "Unknown error"
    if isinstance(exc, httpx.HTTPStatusError):
        status_msg = f"HTTP {exc.response.status_code}"
    elif isinstance(exc, httpx.ConnectError):
        status_msg = "Connection refused — is the Django server running?"
    elif isinstance(exc, httpx.TimeoutException):
        status_msg = "Request timed out"

    return json.dumps(
        {
            "error": True,
            "operation": operation,
            "detail": f"{status_msg}: {str(exc)}",
        }
    )


@tool
async def check_attendance_tool(employee_code: str) -> str:
    """Retrieve the full attendance history for a specific employee.

    Use this tool whenever you need to look up attendance records, check
    how many days an employee was present, absent, late, or on leave, or
    answer questions like "how is X's attendance this month?".

    Args:
        employee_code: The unique employee identifier (e.g. "EMP001").
    """
    try:
        data = await fetch_from_django(f"employee/{employee_code}/attendance/")
    except Exception as exc:
        return _format_error("check_attendance", exc)

    records = data.get("attendance_records", [])
    if not records:
        return json.dumps(
            {"employee_code": employee_code, "message": "No attendance records found."}
        )

    summary = {
        "employee_code": data.get("employee_code"),
        "name": data.get("name"),
        "department": data.get("department"),
        "total_records": len(records),
        "records": records,
    }
    return json.dumps(summary, default=str)


@tool
async def submit_leave_tool(
    employee_code: str,
    leave_type: str,
    start_date: str,
    end_date: str,
    reason: str,
) -> str:
    """Submit a new leave request on behalf of an employee.

    Use this tool when an employee wants to apply for leave. You must
    confirm the leave_type, start_date, end_date, and reason before
    submitting. Valid leave types: sick, casual, annual, unpaid.

    Args:
        employee_code: The unique employee identifier (e.g. "EMP001").
        leave_type: One of: sick, casual, annual, unpaid.
        start_date: Leave start date in YYYY-MM-DD format.
        end_date: Leave end date in YYYY-MM-DD format.
        reason: A clear explanation for the leave request.
    """
    try:
        data = await fetch_from_django(
            f"employee/{employee_code}/leave/submit/",
            method="POST",
            payload={
                "leave_type": leave_type,
                "start_date": start_date,
                "end_date": end_date,
                "reason": reason,
            },
        )
    except Exception as exc:
        return _format_error("submit_leave", exc)

    return json.dumps(
        {
            "status": "submitted",
            "leave_id": data.get("id"),
            "leave_type": data.get("leave_type"),
            "start_date": data.get("start_date"),
            "end_date": data.get("end_date"),
            "approval_status": data.get("status"),
        },
        default=str,
    )


@tool
async def check_leave_status_tool(employee_code: str) -> str:
    """Retrieve all leave requests and their statuses for a specific employee.

    Use this tool when an employee asks about their leave history, pending
    leave requests, or whether a leave was approved or rejected.

    Args:
        employee_code: The unique employee identifier (e.g. "EMP001").
    """
    try:
        data = await fetch_from_django(f"employee/{employee_code}/leave/")
    except Exception as exc:
        return _format_error("check_leave_status", exc)

    leaves = data.get("leave_requests", [])
    if not leaves:
        return json.dumps(
            {"employee_code": employee_code, "message": "No leave requests found."}
        )

    summary = {
        "employee_code": data.get("employee_code"),
        "name": data.get("name"),
        "total_requests": len(leaves),
        "leave_requests": [
            {
                "id": l.get("id"),
                "leave_type": l.get("leave_type"),
                "start_date": l.get("start_date"),
                "end_date": l.get("end_date"),
                "reason": l.get("reason"),
                "status": l.get("status"),
            }
            for l in leaves
        ],
    }
    return json.dumps(summary, default=str)


@tool
async def employee_info_tool(employee_code: str) -> str:
    """Retrieve detailed personal information for an employee.

    Use this tool when an employee asks about their own profile details
    such as department, designation, email, or date joined.

    Args:
        employee_code: The unique employee identifier (e.g. "EMP001").
    """
    try:
        data = await fetch_from_django(f"employee/{employee_code}/")
    except Exception as exc:
        return _format_error("employee_info", exc)

    return json.dumps(
        {
            "employee_code": data.get("employee_code"),
            "first_name": data.get("first_name"),
            "last_name": data.get("last_name"),
            "email": data.get("email"),
            "department": data.get("department"),
            "designation": data.get("designation"),
            "is_active": data.get("is_active"),
            "date_joined": data.get("date_joined"),
        },
        default=str,
    )


@tool
async def attendance_summary_tool(employee_code: str, month: str = "") -> str:
    """Retrieve a summary of attendance statistics for an employee.

    Use this tool when an employee asks questions like "how many days was
    I late this month?", "what's my attendance summary for April?", or
    "give me my attendance stats".

    Args:
        employee_code: The unique employee identifier (e.g. "EMP001").
        month: Optional month filter in YYYY-MM format (e.g. "2026-05").
               Leave empty to get all-time stats.
    """
    try:
        endpoint = f"employee/{employee_code}/attendance/summary/"
        if month:
            endpoint += f"?month={month}"
        data = await fetch_from_django(endpoint)
    except Exception as exc:
        return _format_error("attendance_summary", exc)

    return json.dumps(
        {
            "employee_code": data.get("employee_code"),
            "name": data.get("name"),
            "department": data.get("department"),
            "month": data.get("month"),
            "summary": data.get("summary"),
        },
        default=str,
    )


@tool
async def cancel_leave_tool(employee_code: str, leave_id: int) -> str:
    """Cancel a pending leave request.

    Use this tool when an employee wants to cancel an existing leave
    request that is still in 'pending' status. Only pending leaves can
    be cancelled.

    Args:
        employee_code: The unique employee identifier (e.g. "EMP001").
        leave_id: The numeric ID of the leave request to cancel.
    """
    try:
        data = await fetch_from_django(
            f"employee/{employee_code}/leave/{leave_id}/",
            method="DELETE",
        )
    except Exception as exc:
        return _format_error("cancel_leave", exc)

    return json.dumps(data, default=str)


@tool
async def check_leave_balance_tool(employee_code: str, year: str = "") -> str:
    """Check remaining leave balances for an employee.

    Use this tool when an employee asks about how many leave days they
    have left, their leave quotas, or leave balances by type.

    Args:
        employee_code: The unique employee identifier (e.g. "EMP001").
        year: Optional year filter (e.g. "2026"). Leave empty for all years.
    """
    try:
        endpoint = f"employee/{employee_code}/leave-balance/"
        if year:
            endpoint += f"?year={year}"
        data = await fetch_from_django(endpoint)
    except Exception as exc:
        return _format_error("check_leave_balance", exc)

    balances = data.get("balances", [])
    if not balances:
        return json.dumps(
            {"employee_code": employee_code, "message": "No leave balance records found."}
        )

    return json.dumps(
        {
            "employee_code": data.get("employee_code"),
            "name": data.get("name"),
            "balances": balances,
        },
        default=str,
    )


@tool
async def team_leave_requests_tool(employee_code: str) -> str:
    """View pending leave requests from your direct reports (manager only).

    Use this tool when a manager or admin wants to see all pending leave
    requests awaiting their approval.

    Args:
        employee_code: YOUR employee code (the manager or admin).
    """
    try:
        data = await fetch_from_django(
            f"employee/{employee_code}/team-leaves/",
            extra_headers={"X-Actor-Employee-Code": employee_code},
        )
    except Exception as exc:
        return _format_error("team_leave_requests", exc)

    pending = data.get("pending_leaves", [])
    if not pending:
        return json.dumps(
            {
                "manager_code": employee_code,
                "message": "No pending leave requests from your team.",
            }
        )

    return json.dumps(
        {
            "manager_code": data.get("manager_code"),
            "pending_count": data.get("pending_count"),
            "pending_leaves": pending,
        },
        default=str,
    )


@tool
async def approve_leave_tool(employee_code: str, leave_id: int, comment: str = "") -> str:
    """Approve a pending leave request from one of your direct reports.

    Use this tool when a manager or admin wants to approve a leave request.
    You must be the manager of the employee who submitted the leave, or an admin.

    Args:
        employee_code: YOUR employee code (the approver — manager or admin).
        leave_id: The ID of the leave request to approve.
        comment: Optional approval comment.
    """
    try:
        data = await fetch_with_actor(
            f"leave/{leave_id}/approve/",
            method="POST",
            actor_code=employee_code,
            payload={"comment": comment},
        )
    except Exception as exc:
        return _format_error("approve_leave", exc)

    return json.dumps(data, default=str)


@tool
async def reject_leave_tool(employee_code: str, leave_id: int, reason: str = "") -> str:
    """Reject a pending leave request from one of your direct reports.

    Use this tool when a manager or admin wants to reject a leave request.
    You must be the manager of the employee who submitted the leave, or an admin.
    Always provide a reason for the rejection.

    Args:
        employee_code: YOUR employee code (the rejector — manager or admin).
        leave_id: The ID of the leave request to reject.
        reason: Reason for rejection (required — explain why).
    """
    try:
        data = await fetch_with_actor(
            f"leave/{leave_id}/reject/",
            method="POST",
            actor_code=employee_code,
            payload={"reason": reason},
        )
    except Exception as exc:
        return _format_error("reject_leave", exc)

    return json.dumps(data, default=str)


@tool
async def check_notifications_tool(employee_code: str) -> str:
    """Check your in-app notifications (leave approvals, rejections, etc.).

    Use this tool when an employee wants to check their notifications
    for leave status updates or system messages.

    Args:
        employee_code: Your employee code.
    """
    try:
        data = await fetch_from_django(
            f"employee/{employee_code}/notifications/?unread_only=true"
        )
    except Exception as exc:
        return _format_error("check_notifications", exc)

    notifications = data.get("notifications", [])
    if not notifications:
        return json.dumps(
            {"employee_code": employee_code, "message": "No new notifications."}
        )

    return json.dumps(
        {
            "employee_code": data.get("employee_code"),
            "total": data.get("total"),
            "notifications": notifications,
        },
        default=str,
    )


@tool
async def employee_lookup_tool(employee_code: str, search_term: str) -> str:
    """Look up employee details by employee code.

    Use this tool to find information about a specific employee by their
    employee code. Managers and admins can use this to look up team members.

    Args:
        employee_code: YOUR employee code (for authorization context).
        search_term: The employee code of the person to look up (e.g. "EMP001").
    """
    try:
        data = await fetch_from_django(f"employee/{search_term}/")
    except Exception as exc:
        return _format_error("employee_lookup", exc)

    return json.dumps(
        {
            "employee_code": data.get("employee_code"),
            "first_name": data.get("first_name"),
            "last_name": data.get("last_name"),
            "email": data.get("email"),
            "department": data.get("department"),
            "designation": data.get("designation"),
            "role": data.get("role"),
            "manager_code": data.get("manager_code"),
            "is_active": data.get("is_active"),
        },
        default=str,
    )
