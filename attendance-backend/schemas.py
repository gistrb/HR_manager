from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class AttendanceRecord(BaseModel):
    id: int
    employee: int
    employee_code: str
    date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: str
    remarks: str = ""
    created_at: datetime


class EmployeeAttendanceResponse(BaseModel):
    employee_code: str
    name: str
    department: str
    attendance_records: list[AttendanceRecord] = Field(default_factory=list)


class LeaveRequestPayload(BaseModel):
    leave_type: str
    start_date: date
    end_date: date
    reason: str


class LeaveRequestResponse(BaseModel):
    id: int
    employee: int
    employee_code: str
    leave_type: str
    start_date: date
    end_date: date
    reason: str
    status: str
    created_at: datetime
    updated_at: datetime


class LeaveBalanceItem(BaseModel):
    id: int
    leave_type: str
    year: int
    total_allocated: float
    used: float
    remaining: float


class NotificationItem(BaseModel):
    id: int
    notification_type: str
    title: str
    message: str
    is_read: bool
    related_leave: Optional[int] = None
    created_at: datetime


class TeamLeaveItem(BaseModel):
    id: int
    employee_code: str
    employee_name: str
    leave_type: str
    start_date: date
    end_date: date
    reason: str
    status: str
    created_at: str
