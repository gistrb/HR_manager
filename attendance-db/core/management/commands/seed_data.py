import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.current_user import set_actor
from core.models import AttendanceLog, Employee, LeaveBalance, LeaveRequest


FIRST_NAMES = [
    "David", "Emma", "Frank", "Grace", "Henry", "Ivy", "Jack", "Kelly",
    "Liam", "Mia", "Noah", "Olivia", "Peter", "Quinn", "Ryan", "Sophia",
    "Thomas", "Uma", "Victor", "Wendy", "Xavier", "Yuki", "Zoe", "Aaron",
    "Bella", "Chris", "Diana", "Ethan", "Fiona", "George", "Hannah", "Ian",
    "Julia", "Kevin", "Luna", "Mason", "Nina", "Oscar", "Priya", "Raj",
    "Sarah", "Tony", "Uma", "Vincent", "Willow", "Xena", "Yusuf", "Zara",
]

LAST_NAMES = [
    "Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu",
    "Dang", "Bui", "Do", "Ho", "Ngo", "Duong", "Ly", "Luu",
    "Mai", "Dinh", "Ha", "Truong", "Lam", "Khuong", "Ton", "Chu",
    "Trinh", "Quach", "Thach", "Lac", "Diep", "Giang",
]

DEPARTMENTS = ["Engineering", "Design", "Marketing", "HR", "Finance", "Operations", "Sales", "Product"]
DESIGNATIONS = {
    "Engineering": ["Backend Developer", "Frontend Developer", "DevOps Engineer", "QA Engineer", "Tech Lead"],
    "Design": ["UI Designer", "UX Researcher", "Graphic Designer", "Design Lead"],
    "Marketing": ["Marketing Specialist", "Content Writer", "SEO Analyst", "Brand Manager"],
    "HR": ["HR Specialist", "Recruiter", "HR Director", "Training Coordinator"],
    "Finance": ["Accountant", "Financial Analyst", "Controller", "CFO"],
    "Operations": ["Operations Manager", "Logistics Coordinator", "Supply Chain Analyst"],
    "Sales": ["Sales Representative", "Account Manager", "Sales Director"],
    "Product": ["Product Manager", "Product Owner", "Business Analyst"],
}


class Command(BaseCommand):
    help = "Seed 50+ employees with attendance logs and leave requests."

    def handle(self, *args, **options):
        self.stdout.write("Clearing old data...")
        LeaveRequest.objects.all().delete()
        AttendanceLog.objects.all().delete()
        LeaveBalance.objects.all().delete()
        Employee.objects.all().delete()
        self.stdout.write("Seeding fresh data...\n")

        adm = Employee.objects.create(
            employee_code="ADM001",
            first_name="Alice",
            last_name="Admin",
            email="gistrb9@gmail.com",
            department="HR",
            designation="HR Director",
            role="admin",
            manager=None,
        )
        self.stdout.write(f"  Admin:    {adm}")

        mgr1 = Employee.objects.create(
            employee_code="MGR001",
            first_name="Bob",
            last_name="Williams",
            email="bob@company.com",
            department="Engineering",
            designation="Engineering Manager",
            role="manager",
            manager=adm,
        )
        self.stdout.write(f"  Manager:  {mgr1}")

        mgr2 = Employee.objects.create(
            employee_code="MGR002",
            first_name="Carol",
            last_name="Johnson",
            email="carol@company.com",
            department="Design",
            designation="Design Lead",
            role="manager",
            manager=adm,
        )
        self.stdout.write(f"  Manager:  {mgr2}")

        mgr3 = Employee.objects.create(
            employee_code="MGR003",
            first_name="Daniel",
            last_name="Brown",
            email="daniel@company.com",
            department="Marketing",
            designation="Marketing Director",
            role="manager",
            manager=adm,
        )
        self.stdout.write(f"  Manager:  {mgr3}")

        managers = [mgr1, mgr2, mgr3]
        used_codes = {"ADM001", "MGR001", "MGR002", "MGR003"}
        used_emails = {"admin@company.com", "bob@company.com", "carol@company.com", "daniel@company.com"}

        employees = [adm, mgr1, mgr2, mgr3]
        emp_num = 0
        emp_index = 0

        while emp_num < 47:
            first = FIRST_NAMES[emp_index % len(FIRST_NAMES)]
            last = LAST_NAMES[emp_index % len(LAST_NAMES)]
            email = f"{first.lower()}.{last.lower()}{emp_index}@company.com"

            if email in used_emails:
                emp_index += 1
                continue

            code = f"EMP{emp_num + 1:03d}"
            dept = random.choice(DEPARTMENTS)
            desig = random.choice(DESIGNATIONS[dept])
            role = "employee"
            manager = random.choice(managers)

            if emp_num < 3:
                manager = mgr1
            elif emp_num < 6:
                manager = mgr2
            elif emp_num < 9:
                manager = mgr3

            emp = Employee.objects.create(
                employee_code=code,
                first_name=first,
                last_name=last,
                email=email,
                department=dept,
                designation=desig,
                role=role,
                manager=manager,
            )
            employees.append(emp)
            used_codes.add(code)
            used_emails.add(email)
            emp_num += 1
            emp_index += 1

            if emp_num % 10 == 0:
                self.stdout.write(f"  Employees: {emp_num} created...")

        self.stdout.write(f"\n  Total: {Employee.objects.count()} employees")

        self.stdout.write("\nGenerating attendance logs...")
        today = date.today()
        statuses = ["present", "present", "present", "present", "present", "present", "late", "absent", "on_leave", "half_day"]

        for emp in employees:
            for days_ago in range(60):
                d = today - timedelta(days=days_ago)
                if d.weekday() >= 5:
                    continue

                status = random.choices(statuses, weights=[50, 50, 50, 50, 40, 30, 8, 5, 5, 3], k=1)[0]

                check_in = None
                check_out = None
                if status == "present":
                    hour = random.randint(7, 8)
                    minute = random.randint(0, 59)
                    check_in = timezone.make_aware(
                        timezone.datetime.combine(d, timezone.datetime.min.time()).replace(hour=hour, minute=minute)
                    )
                    check_out = timezone.make_aware(
                        timezone.datetime.combine(d, timezone.datetime.min.time()).replace(hour=17, minute=random.randint(0, 30))
                    )
                elif status == "late":
                    hour = random.randint(9, 10)
                    minute = random.randint(0, 59)
                    check_in = timezone.make_aware(
                        timezone.datetime.combine(d, timezone.datetime.min.time()).replace(hour=hour, minute=minute)
                    )
                    check_out = timezone.make_aware(
                        timezone.datetime.combine(d, timezone.datetime.min.time()).replace(hour=17, minute=random.randint(0, 30))
                    )

                AttendanceLog.objects.create(
                    employee=emp,
                    date=d,
                    check_in=check_in,
                    check_out=check_out,
                    status=status,
                    remarks="" if status == "present" else f"Auto-generated {status}",
                )

        self.stdout.write(f"  Total: {AttendanceLog.objects.count()} attendance logs")

        self.stdout.write("\nGenerating leave requests...")
        leave_types = ["sick", "casual", "annual"]
        leave_reasons = {
            "sick": ["Feeling unwell", "Doctor appointment", "Medical checkup", "Flu", "Migraine"],
            "casual": ["Personal errand", "Family event", "Home maintenance", "Bank work", "Personal matter"],
            "annual": ["Family vacation", "Travel", "Rest and recharge", "Wedding attendance", "Holiday trip"],
        }

        for emp in employees:
            if emp.role in ("admin", "manager"):
                continue

            num_leaves = random.randint(2, 5)
            for _ in range(num_leaves):
                ltype = random.choice(leave_types)
                start = today - timedelta(days=random.randint(10, 50))
                days_count = random.randint(1, 5)
                end = start + timedelta(days=days_count - 1)

                if random.random() < 0.3:
                    status = "pending"
                elif random.random() < 0.6:
                    status = "approved"
                else:
                    status = "rejected"

                set_actor(emp.employee_code)
                leave = LeaveRequest.objects.create(
                    employee=emp,
                    leave_type=ltype,
                    start_date=start,
                    end_date=end,
                    reason=random.choice(leave_reasons[ltype]),
                    status=status,
                )

                if status == "approved" and ltype != "unpaid":
                    balance = LeaveBalance.objects.filter(
                        employee=emp, leave_type=ltype, year=start.year
                    ).first()
                    if balance:
                        balance.used += days_count
                        balance.save(update_fields=["used"])

        set_actor("system")
        self.stdout.write(f"  Total: {LeaveRequest.objects.count()} leave requests")
        self.stdout.write(f"\nDone! Seeded {Employee.objects.count()} employees, "
                          f"{AttendanceLog.objects.count()} logs, "
                          f"{LeaveRequest.objects.count()} leaves.")
