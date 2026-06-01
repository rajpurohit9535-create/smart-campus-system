"""File-based academic record storage (CSV and transcript export)."""

import csv
import os
from typing import List, Optional, Tuple

from models import Student, build_student_dict
from registration import evaluate_grades, register_student
from records import StudentRecordStore

# Paths and filenames
DATA_DIR = "data"
STUDENTS_CSV = "students.csv"
CSV_FIELDNAMES = [
  "student_id",
  "name",
  "age",
  "department",
  "subject_marks",
  "gpa",
  "letter_grade",
  "pass_fail",
  "academic_standing",
  "enrolled_course_codes",
  "room_type",
]


def ensure_data_directory(base_path: str = ".") -> str:
  """
  Create the data directory if it does not exist.

  Args:
    base_path: Project root path.

  Returns:
    Absolute path to the data directory.
  """
  data_path = os.path.join(base_path, DATA_DIR)
  os.makedirs(data_path, exist_ok=True)
  return data_path


def csv_filepath(base_path: str = ".") -> str:
  """Return the full path to students.csv."""
  return os.path.join(ensure_data_directory(base_path), STUDENTS_CSV)


def _parse_marks_field(marks_field: str) -> List[float]:
  """Parse pipe-separated marks from CSV into a list of floats."""
  if not marks_field or not marks_field.strip():
    raise ValueError("Empty subject_marks field in CSV row.")
  return [float(m.strip()) for m in marks_field.split("|")]


def _parse_courses_field(courses_field: str) -> List[str]:
  """Parse pipe-separated course codes; empty field yields empty list."""
  if not courses_field or not courses_field.strip():
    return []
  return [c.strip() for c in courses_field.split("|") if c.strip()]


def student_from_row(row: dict) -> Student:
  """
  Reconstruct a Student from a CSV row dictionary.

  Raises:
    ValueError: On malformed numeric or mark data.
  """
  marks = _parse_marks_field(row["subject_marks"])
  gpa, letter, pass_fail, standing = evaluate_grades(marks)
  return Student(
    student_id=row["student_id"].strip(),
    name=row["name"].strip(),
    age=int(row["age"]),
    department=row["department"].strip(),
    subject_marks=marks,
    gpa=float(row.get("gpa", gpa)),
    letter_grade=row.get("letter_grade", letter),
    pass_fail=row.get("pass_fail", pass_fail),
    academic_standing=row.get("academic_standing", standing),
    enrolled_course_codes=_parse_courses_field(
      row.get("enrolled_course_codes", "")
    ),
    room_type=row.get("room_type", "double").strip().lower(),
  )


def save_students_to_csv(
  store: StudentRecordStore, base_path: str = "."
) -> Tuple[bool, str]:
  """
  Persist all student records to students.csv.

  Args:
    store: Record store containing students.
    base_path: Project root for data directory.

  Returns:
    Tuple of (success flag, message).
  """
  filepath = csv_filepath(base_path)
  file_handle = None
  try:
    file_handle = open(filepath, "w", newline="", encoding="utf-8")
    writer = csv.DictWriter(file_handle, fieldnames=CSV_FIELDNAMES)
    writer.writeheader()
    for student in store.all_students():
      writer.writerow(build_student_dict(student))
    return True, f"Saved {len(store)} student(s) to {filepath}"
  except PermissionError as exc:
    return False, f"Permission denied writing CSV: {exc}"
  except OSError as exc:
    return False, f"OS error saving CSV: {exc}"
  finally:
    if file_handle is not None:
      file_handle.close()


def load_students_from_csv(
  store: StudentRecordStore, base_path: str = ".", merge: bool = True
) -> Tuple[int, str]:
  """
  Load student records from students.csv if the file exists.

  Args:
    store: Target record store.
    base_path: Project root path.
    merge: If True, skip duplicate IDs; if False, overwrite.

  Returns:
    Tuple of (count loaded, status message).
  """
  filepath = csv_filepath(base_path)
  if not os.path.isfile(filepath):
    return 0, f"No CSV file found at {filepath}"

  file_handle = None
  loaded = 0
  try:
    file_handle = open(filepath, "r", newline="", encoding="utf-8")
    reader = csv.DictReader(file_handle)
    for row in reader:
      try:
        student = student_from_row(row)
        if store.contains(student.student_id) and merge:
          continue
        if store.contains(student.student_id):
          store.update(student)
        else:
          store.add(student)
        loaded += 1
      except (ValueError, KeyError) as exc:
        return loaded, f"Skipped invalid row: {exc}"
    return loaded, f"Loaded {loaded} student(s) from {filepath}"
  except FileNotFoundError:
    return 0, f"File not found: {filepath}"
  except PermissionError as exc:
    return 0, f"Permission denied reading CSV: {exc}"
  except OSError as exc:
    return 0, f"OS error loading CSV: {exc}"
  finally:
    if file_handle is not None:
      file_handle.close()


def export_transcript(
  student: Student,
  enrollment_summary: str,
  base_path: str = ".",
) -> Tuple[bool, str]:
  """
  Export a student's academic transcript to a .txt file.

  Args:
    student: Student to export.
    enrollment_summary: Pre-formatted enrollment block.
    base_path: Project root path.

  Returns:
    Tuple of (success, message or filepath).
  """
  data_path = ensure_data_directory(base_path)
  filename = f"transcript_{student.student_id}.txt"
  filepath = os.path.join(data_path, filename)
  file_handle = None
  try:
    marks_str = ", ".join(f"{m:.1f}" for m in student.subject_marks)
    content = [
      "=" * 50,
      "ACADEMIC TRANSCRIPT",
      "=" * 50,
      f"Student ID   : {student.student_id}",
      f"Name         : {student.name}",
      f"Age          : {student.age}",
      f"Department   : {student.department}",
      f"Subject Marks: [{marks_str}]",
      f"GPA (10-pt)  : {student.gpa:.2f}",
      f"Letter Grade : {student.letter_grade}",
      f"Pass/Fail    : {student.pass_fail}",
      f"Standing     : {student.academic_standing}",
      "",
      enrollment_summary,
      "=" * 50,
    ]
    file_handle = open(filepath, "w", encoding="utf-8")
    file_handle.write("\n".join(content))
    return True, f"Transcript exported to {filepath}"
  except PermissionError as exc:
    return False, f"Permission denied writing transcript: {exc}"
  except OSError as exc:
    return False, f"OS error exporting transcript: {exc}"
  finally:
    if file_handle is not None:
      file_handle.close()


def scan_data_directory(base_path: str = ".") -> Tuple[List[str], List[str], str]:
  """
  List all .csv and .txt files in the data/ folder using os.path.

  Args:
    base_path: Project root.

  Returns:
    Tuple of (csv_files, txt_files, status message).
  """
  data_path = ensure_data_directory(base_path)
  csv_files: List[str] = []
  txt_files: List[str] = []
  try:
    for entry in os.listdir(data_path):
      full = os.path.join(data_path, entry)
      if not os.path.isfile(full):
        continue
      lower = entry.lower()
      if lower.endswith(".csv"):
        csv_files.append(entry)
      elif lower.endswith(".txt"):
        txt_files.append(entry)
    csv_files.sort()
    txt_files.sort()
    return csv_files, txt_files, f"Scanned directory: {os.path.abspath(data_path)}"
  except PermissionError as exc:
    return [], [], f"Permission denied scanning data directory: {exc}"
  except OSError as exc:
    return [], [], f"OS error scanning data directory: {exc}"
