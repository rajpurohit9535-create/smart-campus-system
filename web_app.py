"""
Smart Campus Information System — Web interface (localhost).

Run from the project directory:
    pip install -r requirements.txt
    python web_app.py

Then open: http://127.0.0.1:8080

Keep the terminal window open while you use the site.
"""

import os
import socket
import webbrowser
from threading import Timer

from flask import (
  Flask,
  flash,
  redirect,
  render_template,
  request,
  send_from_directory,
  url_for,
)

from analytics import run_analytics
from bootstrap import initialize_system, sync_enrollments_from_students
from enrollment import EnrollmentError, EnrollmentManager
from fees import DEFAULT_RATE_PER_CREDIT, calculate_total_fee
from file_manager import (
  DATA_DIR,
  export_transcript,
  load_students_from_csv,
  save_students_to_csv,
  scan_data_directory,
)
from records import (
  DuplicateStudentError,
  SORT_BY_DEPARTMENT,
  SORT_BY_GPA,
  SORT_BY_NAME,
  StudentRecordStore,
)
from registration import RegistrationError, register_student

# Flask configuration (8080 avoids Windows reserving port 5000)
HOST = "127.0.0.1"
PORT = 8080
SECRET_KEY = "smart-campus-dev-key-change-in-production"

app = Flask(__name__)
app.secret_key = SECRET_KEY

# Shared in-memory state (same as CLI)
store, enrollment_mgr = initialize_system()


def get_students_filtered():
  """Apply search/sort query parameters and return student list."""
  sort_by = request.args.get("sort", SORT_BY_NAME)
  name_q = request.args.get("name", "").strip()
  dept = request.args.get("department", "").strip()
  gpa_min = request.args.get("gpa_min", "").strip()
  gpa_max = request.args.get("gpa_max", "").strip()

  if name_q:
    students = store.search_by_name(name_q)
  elif dept:
    students = store.search_by_department(dept)
  elif gpa_min and gpa_max:
    try:
      students = store.search_by_gpa_range(float(gpa_min), float(gpa_max))
    except ValueError:
      flash("Invalid GPA range values.", "error")
      students = []
  else:
    return store.sort_students(sort_by)

  key_name = lambda s: s.name.lower()
  key_gpa = lambda s: s.gpa
  key_dept = lambda s: (s.department.lower(), s.name.lower())
  key_map = {
    SORT_BY_NAME: key_name,
    SORT_BY_GPA: key_gpa,
    SORT_BY_DEPARTMENT: key_dept,
  }
  return sorted(
    students,
    key=key_map.get(sort_by, key_name),
    reverse=(sort_by == SORT_BY_GPA),
  )


@app.route("/")
def index():
  """Dashboard with summary statistics."""
  students = store.all_students()
  dept_counts = {}
  for s in students:
    dept_counts[s.department] = dept_counts.get(s.department, 0) + 1
  avg_gpa = sum(s.gpa for s in students) / len(students) if students else 0.0
  return render_template(
    "index.html",
    student_count=len(students),
    course_count=len(enrollment_mgr.courses),
    avg_gpa=round(avg_gpa, 2),
    dept_counts=dept_counts,
  )


@app.route("/students")
def students_list():
  """List, search, and sort students."""
  students = get_students_filtered()
  return render_template(
    "students.html",
    students=students,
    sort=request.args.get("sort", SORT_BY_NAME),
    name_q=request.args.get("name", ""),
    department_q=request.args.get("department", ""),
    gpa_min=request.args.get("gpa_min", ""),
    gpa_max=request.args.get("gpa_max", ""),
  )


@app.route("/students/<student_id>")
def student_detail(student_id: str):
  """Single student profile with enrollments."""
  student = store.get(student_id)
  if student is None:
    flash(f"Student '{student_id}' not found.", "error")
    return redirect(url_for("students_list"))
  courses = enrollment_mgr.get_enrolled_courses(student)
  credits = enrollment_mgr.total_credits(student)
  return render_template(
    "student_detail.html",
    student=student,
    courses=courses,
    credits=credits,
  )


@app.route("/register", methods=["GET", "POST"])
def register():
  """Register a new student."""
  if request.method == "GET":
    return render_template("register.html")

  try:
    sid = request.form.get("student_id", "").strip()
    if store.contains(sid):
      flash(f"Student ID '{sid}' already exists.", "error")
      return redirect(url_for("register"))

    marks_raw = request.form.get("subject_marks", "")
    marks = [float(m.strip()) for m in marks_raw.split(",") if m.strip()]
    student = register_student(
      student_id=sid,
      name=request.form.get("name", ""),
      age=int(request.form.get("age", 0)),
      department=request.form.get("department", ""),
      subject_marks=marks,
      room_type=request.form.get("room_type", "double"),
    )
    store.add(student)
    flash(f"Registered {student.name} (GPA {student.gpa:.2f}, {student.letter_grade}).", "success")
    return redirect(url_for("student_detail", student_id=student.student_id))
  except (RegistrationError, DuplicateStudentError, ValueError) as exc:
    flash(str(exc), "error")
    return redirect(url_for("register"))


@app.route("/enrollment", methods=["GET", "POST"])
def enrollment():
  """Enroll or drop a student from a course."""
  courses = enrollment_mgr.list_courses()
  students = store.sort_students(SORT_BY_NAME)

  if request.method == "GET":
    return render_template(
      "enrollment.html",
      courses=courses,
      students=students,
      selected_student=request.args.get("student_id", ""),
    )

  student_id = request.form.get("student_id", "").strip()
  course_code = request.form.get("course_code", "").strip()
  action = request.form.get("action", "enroll")
  student = store.get(student_id)

  if student is None:
    flash(f"Student '{student_id}' not found.", "error")
    return redirect(url_for("enrollment"))

  try:
    if action == "enroll":
      msg = enrollment_mgr.enroll(student, course_code)
    else:
      msg = enrollment_mgr.drop(student, course_code)
    flash(msg, "success")
  except EnrollmentError as exc:
    flash(str(exc), "error")

  return redirect(url_for("student_detail", student_id=student_id))


@app.route("/fees/<student_id>")
def fees(student_id: str):
  """Display itemized fee breakdown for a student."""
  student = store.get(student_id)
  if student is None:
    flash(f"Student '{student_id}' not found.", "error")
    return redirect(url_for("students_list"))

  credits = enrollment_mgr.total_credits(student)
  rate = request.args.get("rate", type=float) or DEFAULT_RATE_PER_CREDIT
  try:
    breakdown = calculate_total_fee(student, credits, rate)
  except ValueError as exc:
    flash(str(exc), "error")
    return redirect(url_for("student_detail", student_id=student_id))

  return render_template(
    "fees.html",
    student=student,
    breakdown=breakdown,
    credits=credits,
    rate=rate,
  )


@app.route("/files", methods=["GET", "POST"])
def files():
  """Save/load CSV and scan data directory."""
  csv_files, txt_files, scan_msg = scan_data_directory()

  if request.method == "POST":
    action = request.form.get("action")
    if action == "save":
      ok, msg = save_students_to_csv(store)
      flash(msg, "success" if ok else "error")
    elif action == "load":
      merge = request.form.get("merge", "yes") == "yes"
      count, msg = load_students_from_csv(store, merge=merge)
      sync_enrollments_from_students(store, enrollment_mgr)
      flash(msg, "success" if count >= 0 else "error")
    return redirect(url_for("files"))

  return render_template(
    "files.html",
    csv_files=csv_files,
    txt_files=txt_files,
    scan_msg=scan_msg,
    student_count=len(store),
  )


@app.route("/transcript/<student_id>", methods=["POST"])
def transcript(student_id: str):
  """Export a student transcript to data/."""
  student = store.get(student_id)
  if student is None:
    flash(f"Student '{student_id}' not found.", "error")
    return redirect(url_for("students_list"))

  summary = enrollment_mgr.format_enrollment_summary(student)
  ok, msg = export_transcript(student, summary)
  flash(msg, "success" if ok else "error")
  return redirect(url_for("student_detail", student_id=student_id))


@app.route("/analytics")
def analytics():
  """Generate analytics summary and display charts."""
  try:
    summary, chart_paths = run_analytics(store)
    charts = [os.path.basename(p) for p in chart_paths]
    return render_template("analytics.html", summary=summary, charts=charts)
  except ValueError as exc:
    flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/data/<path:filename>")
def data_files(filename: str):
  """Serve files from the data/ directory (charts, transcripts)."""
  return send_from_directory(DATA_DIR, filename)


def _port_available(port: int) -> bool:
  """Return True if the port can be bound on localhost."""
  with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
      sock.bind((HOST, port))
      return True
    except OSError:
      return False


def _pick_port() -> int:
  """Prefer PORT; fall back to 5000 or 8888 if busy."""
  for candidate in (PORT, 5000, 8888):
    if _port_available(candidate):
      return candidate
  return PORT


def _open_browser(url: str) -> None:
  """Open the default browser to the app URL."""
  try:
    webbrowser.open(url)
  except OSError:
    pass


if __name__ == "__main__":
  run_port = _pick_port()
  url = f"http://{HOST}:{run_port}"

  print("\n" + "=" * 52)
  print("  SMART CAMPUS WEB SERVER")
  print("=" * 52)
  print(f"  URL: {url}")
  print("\n  IMPORTANT:")
  print("  - Keep this terminal window OPEN (do not press Ctrl+C)")
  print("  - Use the URL above in Edge, Chrome, or Firefox")
  print("  - Cursor Simple Browser may not work; use an external browser")
  print("=" * 52 + "\n")

  Timer(1.0, lambda: _open_browser(url)).start()

  # use_reloader=False prevents silent crash on Windows after "Restarting with stat"
  app.run(host=HOST, port=run_port, debug=False, use_reloader=False, threaded=True)
