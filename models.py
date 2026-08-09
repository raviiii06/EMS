from datetime import date, datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    emp_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    phone = db.Column(db.String(20), unique=True, nullable=True)
    designation = db.Column(db.String(80), nullable=False, default="Software Engineer")
    department = db.Column(db.String(80), nullable=False, default="IT")
    salary = db.Column(db.Integer, nullable=False, default=0)
    leave_balance = db.Column(db.Integer, nullable=False, default=12)
    join_date = db.Column(db.Date, nullable=False, default=date.today)

    attendance_records = db.relationship("Attendance", backref="employee", lazy=True)
    leave_records = db.relationship("Leave", backref="employee", lazy=True)

    def to_dict(self):
        return {
            "emp_id": self.emp_id,
            "name": self.name,
            "designation": self.designation,
            "department": self.department,
            "salary": self.salary,
            "leave_balance": self.leave_balance,
        }


class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    check_in = db.Column(db.DateTime, nullable=True)
    check_out = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Absent")  # Present / Absent / Half Day

    __table_args__ = (db.UniqueConstraint("employee_id", "date", name="uix_emp_date"),)

    def working_hours(self):
        if self.check_in and self.check_out:
            delta = self.check_out - self.check_in
            hours, remainder = divmod(delta.seconds, 3600)
            minutes = remainder // 60
            return f"{hours:02d}h {minutes:02d}m"
        return "--"


class Leave(db.Model):
    __tablename__ = "leaves"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    leave_type = db.Column(db.String(40), nullable=False, default="Casual Leave")
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Pending")  # Pending / Approved / Rejected
    applied_on = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Holiday(db.Model):
    __tablename__ = "holidays"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    date = db.Column(db.Date, nullable=False, unique=True)
