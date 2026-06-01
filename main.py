"""
Smart Campus Information System — CLI entry point.

README — How to run
-------------------
1. Create a virtual environment (optional but recommended):
     python -m venv venv
     venv\\Scripts\\activate        # Windows
     source venv/bin/activate       # macOS / Linux

2. Install dependencies:
     pip install -r requirements.txt

3. Run the CLI application:
     python main.py

   Or run the web interface in your browser:
     python web_app.py
     Then open http://127.0.0.1:5000

4. Use the numbered menu (CLI) or web pages to register students, manage enrollments,
   calculate fees, save/load CSV records, export transcripts, scan
   the data/ folder, and generate analytics charts (saved under data/).

Sample data: 12 students across 5 departments are pre-loaded on first run.
"""

import sys
from typing import List, Optional

from analytics import run_analytics
from enrollment import EnrollmentError, EnrollmentManager
from fees import DEFAULT_RATE_PER_CREDIT, calculate_total_fee, format_fee_breakdown
from bootstrap import sync_enrollments_from_students
from file_manager import (
  export_transcript,
  load_students_from_csv,
  save_students_to_csv,
  scan_data_directory,
)
from records import (
  DuplicateStudentError,
  RecordNotFoundError,
  SORT_BY_DEPARTMENT,
  SORT_BY_GPA,
  SORT_BY_NAME,
  StudentRecordStore,
  format_student_table,
)
from registration import RegistrationError, format_registration_summary, register_student
from bootstrap import initialize_system

# Menu option labels
MENU_REGISTER = "1"
MENU_VIEW_SEARCH = "2"
MENU_ENROLL = "3"
MENU_FEES = "4"
MENU_FILE_IO = "5"
MENU_TRANSCRIPT = "6"
MENU_SCAN = "7"
MENU_ANALYTICS = "8"
MENU_EXIT = "9"

MENU_BANNER = """
+======================================================+
|     SMART CAMPUS INFORMATION SYSTEM                  |
+======================================================+
  1. Register new student
  2. View / search / sort students
  3. Enroll / drop student from course
  4. Calculate and display student fees
  5. Save records to file / Load from file
  6. Export student transcript
  7. Scan data directory for files
  8. Generate performance analytics + charts
  9. Exit
"""


def prompt(message: str) -> str:
  """Read a trimmed line of user input."""
  return input(message).strip()


def prompt_int(message: str, default: Optional[int] = None) -> int:
  """Read an integer from the user with optional default."""
  raw = prompt(message)
  if not raw and default is not None:
    return default
  return int(raw)


def prompt_float(message: str) -> float:
  """Read a float from the user."""
  return float(prompt(message))


def prompt_marks() -> List[float]:
  """Read comma-separated subject marks from the user."""
  raw = prompt("Enter subject marks (comma-separated, 0–100): ")
  return [float(m.strip()) for m in raw.split(",") if m.strip()]


def get_student_by_id(store: StudentRecordStore) -> Optional[object]:
  """Prompt for a student ID and return the Student or None."""
  sid = prompt("Enter student ID: ")
  student = store.get(sid)
  if student is None:
    print(f"No student found with ID '{sid}'.")
  return student


def handle_register(store: StudentRecordStore) -> None:
  """Menu option 1: register a new student."""
  try:
    sid = prompt("Student ID: ")
    if store.contains(sid):
      print(f"Student ID '{sid}' already exists.")
      return
    name = prompt("Full name: ")
    age = prompt_int("Age: ")
    department = prompt("Department: ")
    marks = prompt_marks()
    room = prompt("Room type (single/double/triple) [double]: ") or "double"
    student = register_student(sid, name, age, department, marks, room)
    store.add(student)
    print(format_registration_summary(student))
  except (RegistrationError, DuplicateStudentError, ValueError) as exc:
    print(f"Registration failed: {exc}")


def handle_view_search_sort(store: StudentRecordStore) -> None:
  """Menu option 2: view, search, or sort student records."""
  print("\n  a) View all students")
  print("  b) Search by name")
  print("  c) Search by department")
  print("  d) Search by GPA range")
  print("  e) Sort students")
  choice = prompt("Choose [a–e]: ").lower()

  if choice == "a":
    students = store.sort_students(SORT_BY_NAME)
    print(format_student_table(students, title="All Students"))
    return

  if choice == "b":
    query = prompt("Name (partial match): ")
    students = store.search_by_name(query)
    print(format_student_table(students, title=f"Name search: '{query}'"))
    return

  if choice == "c":
    dept = prompt("Department: ")
    students = store.search_by_department(dept)
    print(format_student_table(students, title=f"Department: {dept}"))
    return

  if choice == "d":
    try:
      lo = prompt_float("Minimum GPA: ")
      hi = prompt_float("Maximum GPA: ")
      students = store.search_by_gpa_range(lo, hi)
      print(format_student_table(students, title=f"GPA range [{lo}, {hi}]"))
    except ValueError as exc:
      print(f"Invalid GPA range: {exc}")
    return

  if choice == "e":
    print("  Sort by: 1=name  2=GPA (high→low)  3=department")
    sort_choice = prompt("Choice [1–3]: ")
    sort_map = {"1": SORT_BY_NAME, "2": SORT_BY_GPA, "3": SORT_BY_DEPARTMENT}
    sort_by = sort_map.get(sort_choice, SORT_BY_NAME)
    students = store.sort_students(sort_by)
    print(format_student_table(students, title=f"Sorted by {sort_by}"))
    return

  print("Invalid choice.")


def handle_enrollment(
  store: StudentRecordStore, enrollment_mgr: EnrollmentManager
) -> None:
  """Menu option 3: enroll or drop courses."""
  print(enrollment_mgr.format_catalog_table())
  student = get_student_by_id(store)
  if student is None:
    return

  action = prompt("Action — (e)nroll or (d)rop? ").lower()
  code = prompt("Course code: ")
  try:
    if action.startswith("e"):
      msg = enrollment_mgr.enroll(student, code)
    elif action.startswith("d"):
      msg = enrollment_mgr.drop(student, code)
    else:
      print("Invalid action. Use 'e' or 'd'.")
      return
    print(msg)
    print(enrollment_mgr.format_enrollment_summary(student))
  except EnrollmentError as exc:
    print(f"Enrollment error: {exc}")


def handle_fees(
  store: StudentRecordStore, enrollment_mgr: EnrollmentManager
) -> None:
  """Menu option 4: calculate and display fees."""
  student = get_student_by_id(store)
  if student is None:
    return
  credits = enrollment_mgr.total_credits(student)
  if credits == 0:
    print("Student has no enrollments; using 0 credits for tuition.")
  try:
    rate_raw = prompt(
      f"Rate per credit [{DEFAULT_RATE_PER_CREDIT}]: "
    )
    rate = float(rate_raw) if rate_raw else DEFAULT_RATE_PER_CREDIT
    breakdown = calculate_total_fee(student, credits, rate)
    print(format_fee_breakdown(student, breakdown))
  except ValueError as exc:
    print(f"Fee calculation error: {exc}")


def handle_file_io(store: StudentRecordStore) -> None:
  """Menu option 5: save or load CSV records."""
  print("  a) Save to CSV")
  print("  b) Load from CSV")
  choice = prompt("Choose [a/b]: ").lower()
  if choice == "a":
    ok, msg = save_students_to_csv(store)
    print(msg if ok else f"Error: {msg}")
  elif choice == "b":
    merge = prompt("Merge mode — skip duplicates? [Y/n]: ").lower() != "n"
    count, msg = load_students_from_csv(store, merge=merge)
    print(msg)
    if count:
      print(f"Store now has {len(store)} student(s).")
  else:
    print("Invalid choice.")


def handle_transcript(
  store: StudentRecordStore, enrollment_mgr: EnrollmentManager
) -> None:
  """Menu option 6: export academic transcript."""
  student = get_student_by_id(store)
  if student is None:
    return
  summary = enrollment_mgr.format_enrollment_summary(student)
  ok, msg = export_transcript(student, summary)
  print(msg if ok else f"Error: {msg}")


def handle_scan() -> None:
  """Menu option 7: scan data directory for CSV and TXT files."""
  csv_files, txt_files, status = scan_data_directory()
  print(status)
  print(f"\nCSV files ({len(csv_files)}):")
  for name in csv_files:
    print(f"  • {name}")
  if not csv_files:
    print("  (none)")

  print(f"\nTXT files ({len(txt_files)}):")
  for name in txt_files:
    print(f"  • {name}")
  if not txt_files:
    print("  (none)")


def handle_analytics(store: StudentRecordStore) -> None:
  """Menu option 8: generate analytics summary and charts."""
  try:
    summary, charts = run_analytics(store)
    print(summary)
    print("\nCharts saved:")
    for path in charts:
      print(f"  • {path}")
  except ValueError as exc:
    print(f"Analytics error: {exc}")
  except ImportError as exc:
    print(f"Missing analytics dependency: {exc}")


def main() -> None:
  """Run the main menu loop."""
  store, enrollment_mgr = initialize_system(verbose=True)

  while True:
    print(MENU_BANNER)
    choice = prompt("Select option [1–9]: ")

    if choice == MENU_REGISTER:
      handle_register(store)
    elif choice == MENU_VIEW_SEARCH:
      handle_view_search_sort(store)
    elif choice == MENU_ENROLL:
      handle_enrollment(store, enrollment_mgr)
    elif choice == MENU_FEES:
      handle_fees(store, enrollment_mgr)
    elif choice == MENU_FILE_IO:
      handle_file_io(store)
    elif choice == MENU_TRANSCRIPT:
      handle_transcript(store, enrollment_mgr)
    elif choice == MENU_SCAN:
      handle_scan()
    elif choice == MENU_ANALYTICS:
      handle_analytics(store)
    elif choice == MENU_EXIT:
      print("Thank you for using Smart Campus. Goodbye!")
      sys.exit(0)
    else:
      print("Invalid option. Please enter 1–9.")

    prompt("\nPress Enter to continue...")


if __name__ == "__main__":
  main()
