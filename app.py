import os
from datetime import date, datetime, timedelta

from flask import Flask, render_template, request, redirect, url_for, session, flash

from models import db, Employee, Attendance, Leave, Holiday

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key-in-production"
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(BASE_DIR, 'ems.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# ---------- helpers ----------
def current_employee():
    emp_id = session.get("employee_id")
    if not emp_id:
        return None
    return Employee.query.get(emp_id)


def login_required(view):
    def wrapped(*args, **kwargs):
        if not current_employee():
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


# ---------- routes ----------
@app.route("/", methods=["GET"])
def login():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def do_login():
    identifier = request.form.get("identifier", "").strip()
    if not identifier:
        flash("Please enter email, phone or employee ID")
        return redirect(url_for("login"))

    employee = Employee.query.filter(
        (Employee.email == identifier)
        | (Employee.phone == identifier)
        | (Employee.emp_id == identifier)
    ).first()

    if not employee:
        flash("No employee found with that email / phone / ID")
        return redirect(url_for("login"))

    session["employee_id"] = employee.id
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    employee = current_employee()
    today = date.today()

    # attendance present-count this month
    month_start = today.replace(day=1)
    present_count = Attendance.query.filter(
        Attendance.employee_id == employee.id,
        Attendance.date >= month_start,
        Attendance.status == "Present",
    ).count()

    today_att = Attendance.query.filter_by(employee_id=employee.id, date=today).first()

    next_holiday = Holiday.query.filter(Holiday.date >= today).order_by(Holiday.date.asc()).first()

    return render_template(
        "dashboard.html",
        employee=employee,
        present_count=present_count,
        today_att=today_att,
        next_holiday=next_holiday,
        today=today,
    )


@app.route("/checkin", methods=["POST"])
@login_required
def checkin():
    employee = current_employee()
    today = date.today()
    record = Attendance.query.filter_by(employee_id=employee.id, date=today).first()
    if not record:
        record = Attendance(employee_id=employee.id, date=today)
        db.session.add(record)
    if not record.check_in:
        record.check_in = datetime.now()
        record.status = "Present"
    db.session.commit()
    return redirect(url_for("dashboard"))


@app.route("/checkout", methods=["POST"])
@login_required
def checkout():
    employee = current_employee()
    today = date.today()
    record = Attendance.query.filter_by(employee_id=employee.id, date=today).first()
    if record and record.check_in and not record.check_out:
        record.check_out = datetime.now()
        db.session.commit()
    return redirect(url_for("dashboard"))


@app.route("/apply-leave", methods=["POST"])
@login_required
def apply_leave():
    employee = current_employee()
    start = request.form.get("start_date")
    end = request.form.get("end_date")
    leave_type = request.form.get("leave_type", "Casual Leave")
    reason = request.form.get("reason", "")

    if not start or not end:
        flash("Please provide start and end dates")
        return redirect(url_for("dashboard"))

    leave = Leave(
        employee_id=employee.id,
        leave_type=leave_type,
        start_date=datetime.strptime(start, "%Y-%m-%d").date(),
        end_date=datetime.strptime(end, "%Y-%m-%d").date(),
        reason=reason,
    )
    db.session.add(leave)
    db.session.commit()
    flash("Leave application submitted")
    return redirect(url_for("dashboard"))


# ---------- db init / seed ----------
def seed_data():
    if Employee.query.first():
        return  # already seeded

    emp = Employee(
        emp_id="EMP2026001",
        name="Raviteja Devadurga",
        email="ravi@example.com",
        phone="9999999999",
        designation="Software Engineer",
        department="IT",
        salary=45000,
        leave_balance=8,
        join_date=date(2026, 1, 5),
    )
    db.session.add(emp)

    holiday = Holiday(name="Independence Day", date=date(2026, 8, 15))
    db.session.add(holiday)

    db.session.commit()

    # backfill 24 "present" days this month for demo purposes
    today = date.today()
    for i in range(1, 25):
        d = today.replace(day=1) - timedelta(days=0)
        d = d.replace(day=min(i, 28))
        if d >= today:
            continue
        existing = Attendance.query.filter_by(employee_id=emp.id, date=d).first()
        if not existing:
            db.session.add(Attendance(employee_id=emp.id, date=d, status="Present"))
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_data()


if __name__ == "__main__":
    app.run(debug=True)
