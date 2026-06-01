"""Pre-populated sample students and enrollments for demonstration."""

from typing import List, Tuple

from enrollment import EnrollmentError, EnrollmentManager
from models import Student
from registration import register_student
from records import StudentRecordStore

# Sample student raw data: id, name, age, department, marks, room_type
SAMPLE_STUDENT_SPECS: List[Tuple[str, str, int, str, List[float], str]] = [
  ("S001", "Aarav Sharma", 20, "Computer Science", [92, 88, 95, 90], "single"),
  ("S002", "Priya Nair", 19, "Computer Science", [78, 82, 75, 80], "double"),
  ("S003", "Rohan Mehta", 21, "Mathematics", [65, 70, 68, 72], "triple"),
  ("S004", "Ananya Iyer", 22, "Physics", [88, 91, 85, 89], "double"),
  ("S005", "Vikram Singh", 20, "Economics", [55, 58, 52, 60], "double"),
  ("S006", "Meera Patel", 18, "Computer Science", [96, 94, 98, 95], "single"),
  ("S007", "Arjun Das", 23, "Mathematics", [82, 79, 84, 81], "double"),
  ("S008", "Kavya Reddy", 19, "Physics", [48, 52, 45, 50], "triple"),
  ("S009", "Dev Malhotra", 21, "Economics", [73, 76, 70, 74], "double"),
  ("S010", "Ishita Bose", 20, "English", [86, 83, 88, 85], "single"),
  ("S011", "Sanjay Kumar", 22, "English", [61, 64, 59, 62], "triple"),
  ("S012", "Neha Gupta", 19, "Mathematics", [91, 89, 93, 90], "double"),
]

# (student_id, course_code) enrollments to apply after registration
SAMPLE_ENROLLMENTS: List[Tuple[str, str]] = [
  ("S001", "CS101"),
  ("S001", "MA101"),
  ("S001", "CS201"),
  ("S002", "CS101"),
  ("S002", "EN101"),
  ("S003", "MA101"),
  ("S003", "MA201"),
  ("S004", "PH101"),
  ("S004", "MA101"),
  ("S005", "EC101"),
  ("S006", "CS101"),
  ("S006", "CS201"),
  ("S006", "CS301"),
  ("S007", "MA101"),
  ("S007", "MA201"),
  ("S008", "PH101"),
  ("S009", "EC101"),
  ("S010", "EN101"),
  ("S011", "EN101"),
  ("S012", "MA101"),
  ("S012", "MA201"),
  ("S012", "CS101"),
]


def create_sample_students() -> List[Student]:
  """Build validated Student instances from sample specifications."""
  return [
    register_student(sid, name, age, dept, marks, room)
    for sid, name, age, dept, marks, room in SAMPLE_STUDENT_SPECS
  ]


def populate_sample_data(
  store: StudentRecordStore, enrollment_mgr: EnrollmentManager
) -> int:
  """
  Load sample students and apply sample course enrollments.

  Args:
    store: Target record store.
    enrollment_mgr: Enrollment manager for course linking.

  Returns:
    Number of students added.
  """
  count = 0
  for student in create_sample_students():
    if not store.contains(student.student_id):
      store.add(student)
      count += 1

  for student_id, course_code in SAMPLE_ENROLLMENTS:
    student = store.get(student_id)
    if student is None:
      continue
    try:
      enrollment_mgr.enroll(student, course_code)
    except EnrollmentError:
      pass

  # Sync course rosters from student records
  for course in enrollment_mgr.courses.values():
    course.enrolled_student_ids.clear()
  for student in store.all_students():
    for code in student.enrolled_course_codes:
      course = enrollment_mgr.get_course(code)
      if course:
        course.enrolled_student_ids.add(student.student_id)

  return count
