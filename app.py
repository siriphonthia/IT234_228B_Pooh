from flask import Flask, render_template, request, redirect, url_for, flash, g
import sqlite3, os
from datetime import date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "Smart_Office.db")

app = Flask(__name__)
app.secret_key = "it234-mini-project"

PRIORITIES = ["ต่ำ", "ปกติ", "สูง", "เร่งด่วน"]
STATUSES = ["รอดำเนินการ", "กำลังซ่อม", "เสร็จสิ้น"]

# SQL JOIN หลัก: เชื่อมครบทั้ง 7 ตาราง
REQUEST_JOIN = """
SELECT r.request_id, e.emp_name AS reporter, d.dept_name, r.issue, r.priority, r.status, r.request_date,
       a.asset_name, a.asset_type,
       rm.room_number, b.building_name,
       t.tech_name
FROM Maintenance_Requests r
JOIN Assets a      ON r.asset_id = a.asset_id
JOIN Rooms rm      ON a.room_id = rm.room_id
JOIN Buildings b   ON rm.building_id = b.building_id
JOIN Employees e   ON r.employee_id = e.employee_id
JOIN Departments d ON e.dept_id = d.dept_id
LEFT JOIN Technicians t ON r.tech_id = t.tech_id
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def form_options(db):
    assets = db.execute("""
        SELECT a.asset_id, a.asset_name, rm.room_number, b.building_name
        FROM Assets a JOIN Rooms rm ON a.room_id = rm.room_id
        JOIN Buildings b ON rm.building_id = b.building_id
        ORDER BY b.building_name, rm.room_number""").fetchall()
    techs = db.execute("SELECT tech_id, tech_name, specialty FROM Technicians ORDER BY tech_name").fetchall()
    emps = db.execute("""SELECT e.employee_id, e.emp_name, d.dept_name FROM Employees e
        JOIN Departments d ON e.dept_id = d.dept_id ORDER BY e.emp_name""").fetchall()
    return assets, techs, emps


# ---------- Dashboard ----------
@app.route("/")
def index():
    db = get_db()
    stats = {
        "total": db.execute("SELECT COUNT(*) FROM Maintenance_Requests").fetchone()[0],
        "pending": db.execute("SELECT COUNT(*) FROM Maintenance_Requests WHERE status='รอดำเนินการ'").fetchone()[0],
        "working": db.execute("SELECT COUNT(*) FROM Maintenance_Requests WHERE status='กำลังซ่อม'").fetchone()[0],
        "done": db.execute("SELECT COUNT(*) FROM Maintenance_Requests WHERE status='เสร็จสิ้น'").fetchone()[0],
    }
    by_building = db.execute("""
        SELECT b.building_name, COUNT(r.request_id) AS cnt
        FROM Buildings b
        JOIN Rooms rm ON rm.building_id = b.building_id
        JOIN Assets a ON a.room_id = rm.room_id
        JOIN Maintenance_Requests r ON r.asset_id = a.asset_id
        GROUP BY b.building_id ORDER BY cnt DESC""").fetchall()
    by_tech = db.execute("""
        SELECT t.tech_name, t.specialty, COUNT(r.request_id) AS cnt
        FROM Technicians t LEFT JOIN Maintenance_Requests r ON r.tech_id = t.tech_id
        GROUP BY t.tech_id ORDER BY cnt DESC LIMIT 5""").fetchall()
    by_dept = db.execute("""
        SELECT d.dept_name, COUNT(r.request_id) AS cnt
        FROM Departments d
        JOIN Employees e ON e.dept_id = d.dept_id
        JOIN Maintenance_Requests r ON r.employee_id = e.employee_id
        GROUP BY d.dept_id ORDER BY cnt DESC LIMIT 5""").fetchall()
    urgent = db.execute(REQUEST_JOIN + """
        WHERE r.status != 'เสร็จสิ้น' AND r.priority IN ('สูง','เร่งด่วน')
        ORDER BY r.request_date DESC""").fetchall()
    return render_template("index.html", stats=stats, by_building=by_building,
                           by_tech=by_tech, by_dept=by_dept, urgent=urgent)


# ---------- CRUD: Maintenance_Requests ----------
@app.route("/requests")
def requests_list():
    db = get_db()
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    sql = REQUEST_JOIN + " WHERE 1=1"
    params = []
    if q:
        sql += " AND (r.issue LIKE ? OR a.asset_name LIKE ? OR e.emp_name LIKE ?)"
        params += [f"%{q}%"] * 3
    if status:
        sql += " AND r.status = ?"
        params.append(status)
    sql += " ORDER BY r.request_id DESC"
    rows = db.execute(sql, params).fetchall()
    return render_template("requests.html", rows=rows, q=q, status=status, statuses=STATUSES)


@app.route("/requests/add", methods=["GET", "POST"])
def request_add():
    db = get_db()
    if request.method == "POST":
        f = request.form
        if not f["issue"].strip():
            flash("กรุณากรอกอาการที่พบ", "error")
        else:
            db.execute("""INSERT INTO Maintenance_Requests
                (asset_id, tech_id, employee_id, issue, priority, status, request_date)
                VALUES (?,?,?,?,?,?,?)""",
                (f["asset_id"], f["tech_id"] or None, f["employee_id"], f["issue"].strip(),
                 f["priority"], f["status"], f["request_date"]))
            db.commit()
            flash("เพิ่มใบแจ้งซ่อมเรียบร้อย", "ok")
            return redirect(url_for("requests_list"))
    assets, techs, emps = form_options(db)
    return render_template("request_form.html", r=None, assets=assets, techs=techs, emps=emps,
                           priorities=PRIORITIES, statuses=STATUSES, today=date.today().isoformat())


@app.route("/requests/<int:rid>/edit", methods=["GET", "POST"])
def request_edit(rid):
    db = get_db()
    r = db.execute("SELECT * FROM Maintenance_Requests WHERE request_id=?", (rid,)).fetchone()
    if r is None:
        flash("ไม่พบใบแจ้งซ่อมนี้", "error")
        return redirect(url_for("requests_list"))
    if request.method == "POST":
        f = request.form
        db.execute("""UPDATE Maintenance_Requests SET asset_id=?, tech_id=?, employee_id=?, issue=?,
                      priority=?, status=?, request_date=? WHERE request_id=?""",
                   (f["asset_id"], f["tech_id"] or None, f["employee_id"], f["issue"].strip(),
                    f["priority"], f["status"], f["request_date"], rid))
        db.commit()
        flash("บันทึกการแก้ไขเรียบร้อย", "ok")
        return redirect(url_for("requests_list"))
    assets, techs, emps = form_options(db)
    return render_template("request_form.html", r=r, assets=assets, techs=techs, emps=emps,
                           priorities=PRIORITIES, statuses=STATUSES, today=r["request_date"])


@app.route("/requests/<int:rid>/delete", methods=["POST"])
def request_delete(rid):
    db = get_db()
    db.execute("DELETE FROM Maintenance_Requests WHERE request_id=?", (rid,))
    db.commit()
    flash("ลบใบแจ้งซ่อมเรียบร้อย", "ok")
    return redirect(url_for("requests_list"))


# ---------- Read: ตารางอื่น (แสดงความเชื่อมโยงด้วย JOIN) ----------
@app.route("/assets")
def assets_list():
    rows = get_db().execute("""
        SELECT a.asset_id, a.asset_name, a.asset_type, a.serial_number, a.install_date,
               rm.room_number, b.building_name,
               COUNT(r.request_id) AS repair_count
        FROM Assets a
        JOIN Rooms rm ON a.room_id = rm.room_id
        JOIN Buildings b ON rm.building_id = b.building_id
        LEFT JOIN Maintenance_Requests r ON r.asset_id = a.asset_id
        GROUP BY a.asset_id ORDER BY b.building_name, rm.room_number""").fetchall()
    return render_template("assets.html", rows=rows)


@app.route("/technicians")
def technicians_list():
    rows = get_db().execute("""
        SELECT t.*, COUNT(r.request_id) AS job_count,
               SUM(CASE WHEN r.status != 'เสร็จสิ้น' THEN 1 ELSE 0 END) AS open_jobs
        FROM Technicians t LEFT JOIN Maintenance_Requests r ON r.tech_id = t.tech_id
        GROUP BY t.tech_id ORDER BY t.tech_name""").fetchall()
    return render_template("technicians.html", rows=rows)


@app.route("/locations")
def locations_list():
    rows = get_db().execute("""
        SELECT b.building_name, b.floors, b.location, rm.room_number, rm.floor, rm.room_type
        FROM Buildings b LEFT JOIN Rooms rm ON rm.building_id = b.building_id
        ORDER BY b.building_name, rm.room_number""").fetchall()
    return render_template("locations.html", rows=rows)


# ---------- CRUD: Employees (ผู้แจ้งซ่อม) ----------
def dept_list(db):
    return db.execute("SELECT dept_id, dept_name FROM Departments ORDER BY dept_name").fetchall()


@app.route("/employees")
def employees_list():
    rows = get_db().execute("""
        SELECT e.employee_id, e.emp_name, e.position, e.email, d.dept_name,
               COUNT(r.request_id) AS req_count
        FROM Employees e
        JOIN Departments d ON e.dept_id = d.dept_id
        LEFT JOIN Maintenance_Requests r ON r.employee_id = e.employee_id
        GROUP BY e.employee_id ORDER BY d.dept_name, e.emp_name""").fetchall()
    return render_template("employees.html", rows=rows)


@app.route("/employees/add", methods=["GET", "POST"])
def employee_add():
    db = get_db()
    if request.method == "POST":
        f = request.form
        try:
            db.execute("INSERT INTO Employees(dept_id, emp_name, position, email) VALUES (?,?,?,?)",
                       (f["dept_id"], f["emp_name"].strip(), f["position"].strip(), f["email"].strip()))
            db.commit()
            flash("เพิ่มพนักงานเรียบร้อย", "ok")
            return redirect(url_for("employees_list"))
        except sqlite3.IntegrityError:
            flash("อีเมลนี้มีอยู่ในระบบแล้ว กรุณาใช้อีเมลอื่น", "error")
    return render_template("employee_form.html", e=None, depts=dept_list(db))


@app.route("/employees/<int:eid>/edit", methods=["GET", "POST"])
def employee_edit(eid):
    db = get_db()
    e = db.execute("SELECT * FROM Employees WHERE employee_id=?", (eid,)).fetchone()
    if e is None:
        flash("ไม่พบพนักงานนี้", "error")
        return redirect(url_for("employees_list"))
    if request.method == "POST":
        f = request.form
        try:
            db.execute("UPDATE Employees SET dept_id=?, emp_name=?, position=?, email=? WHERE employee_id=?",
                       (f["dept_id"], f["emp_name"].strip(), f["position"].strip(), f["email"].strip(), eid))
            db.commit()
            flash("บันทึกการแก้ไขเรียบร้อย", "ok")
            return redirect(url_for("employees_list"))
        except sqlite3.IntegrityError:
            flash("อีเมลนี้มีอยู่ในระบบแล้ว กรุณาใช้อีเมลอื่น", "error")
    return render_template("employee_form.html", e=e, depts=dept_list(db))


@app.route("/employees/<int:eid>/delete", methods=["POST"])
def employee_delete(eid):
    db = get_db()
    try:
        db.execute("DELETE FROM Employees WHERE employee_id=?", (eid,))
        db.commit()
        flash("ลบพนักงานเรียบร้อย", "ok")
    except sqlite3.IntegrityError:
        flash("ลบไม่ได้ เพราะพนักงานคนนี้มีใบแจ้งซ่อมอยู่ในระบบ (ป้องกันข้อมูลกำพร้าด้วย Foreign Key)", "error")
    return redirect(url_for("employees_list"))


@app.route("/departments")
def departments_list():
    rows = get_db().execute("""
        SELECT d.dept_name, d.floor_loc, COUNT(DISTINCT e.employee_id) AS emp_count,
               COUNT(r.request_id) AS req_count
        FROM Departments d
        LEFT JOIN Employees e ON e.dept_id = d.dept_id
        LEFT JOIN Maintenance_Requests r ON r.employee_id = e.employee_id
        GROUP BY d.dept_id ORDER BY d.dept_name""").fetchall()
    return render_template("departments.html", rows=rows)


if __name__ == "__main__":
    app.run(debug=True)
