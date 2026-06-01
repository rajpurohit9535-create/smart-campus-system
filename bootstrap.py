"""Shared application bootstrap for CLI and web entry points."""

from enrollment import EnrollmentManager
from file_manager import load_students_from_csv
from records import StudentRecordStore
from sample_data import populate_sample_data


def sync_enrollments_from_students(
  store: StudentRecordStore, enrollment_mgr: EnrollmentManager
) -> None:
  """Rebuild course rosters from loaded student enrollment lists."""
  for course in enrollment_mgr.courses.values():
    course.enrolled_student_ids.clear()
  for student in store.all_students():
    for code in student.enrolled_course_codes:
      course = enrollment_mgr.get_course(code)
      if course:
        course.enrolled_student_ids.add(student.student_id)


def initialize_system(verbose: bool = False) -> tuple:
  """
  Bootstrap stores, load CSV if present, and seed sample data.

  Args:
    verbose: If True, print startup messages (CLI use).

  Returns:
    Tuple of (StudentRecordStore, EnrollmentManager).
  """
  store = StudentRecordStore()
  enrollment_mgr = EnrollmentManager()

  count, msg = load_students_from_csv(store, merge=True)
  if count > 0:
    sync_enrollments_from_students(store, enrollment_mgr)
    if verbose:
      print(f"Startup: {msg}")
  else:
    added = populate_sample_data(store, enrollment_mgr)
    if verbose:
      print(f"Loaded {added} sample student(s) for demonstration.")

  return store, enrollment_mgr
