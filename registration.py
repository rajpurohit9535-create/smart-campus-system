"""Student registration and grade evaluation logic."""

from typing import List, Tuple

from models import (
  MARK_D,
  Student,
  average_mark_to_letter,
  marks_to_gpa,
)

# Validation bounds
MIN_AGE = 15
MAX_AGE = 60
MIN_MARK = 0.0
MAX_MARK = 100.0

# Academic standing thresholds (10-point GPA)
GPA_DISTINCTION = 8.5
GPA_FIRST_CLASS = 7.0
GPA_PASS = 5.0

# Pass/fail based on average mark
PASS_MARK_THRESHOLD = 50.0

STATUS_PASS = "Pass"
STATUS_FAIL = "Fail"
STANDING_DISTINCTION = "Distinction"
STANDING_FIRST_CLASS = "First Class"
STANDING_PASS = "Pass"
STANDING_FAIL = "Fail"


class RegistrationError(ValueError):
  """Raised when student registration validation fails."""


def validate_name(name: str) -> None:
  """
  Ensure the student name is non-empty after stripping whitespace.

  Raises:
    RegistrationError: If name is empty.
  """
  if not name or not name.strip():
    raise RegistrationError("Name cannot be empty.")


def validate_age(age: int) -> None:
  """
  Ensure age falls within the allowed academic range.

  Raises:
    RegistrationError: If age is out of range.
  """
  if age < MIN_AGE or age > MAX_AGE:
    raise RegistrationError(f"Age must be between {MIN_AGE} and {MAX_AGE}.")


def validate_marks(marks: List[float]) -> None:
  """
  Ensure all marks are within the valid percentage range.

  Raises:
    RegistrationError: If any mark is invalid or list is empty.
  """
  if not marks:
    raise RegistrationError("At least one subject mark is required.")
  for mark in marks:
    if mark < MIN_MARK or mark > MAX_MARK:
      raise RegistrationError(
        f"Each mark must be between {MIN_MARK} and {MAX_MARK}."
      )


def determine_pass_fail(average_mark: float) -> str:
  """
  Determine pass or fail status from average mark.

  Args:
    average_mark: Mean percentage across subjects.

  Returns:
    STATUS_PASS or STATUS_FAIL.
  """
  if average_mark >= PASS_MARK_THRESHOLD:
    return STATUS_PASS
  return STATUS_FAIL


def determine_academic_standing(gpa: float, pass_fail: str) -> str:
  """
  Assign academic standing from GPA and pass/fail status.

  Args:
    gpa: Student GPA on a 10-point scale.
    pass_fail: Pass or fail status string.

  Returns:
    Standing label (Distinction / First Class / Pass / Fail).
  """
  if pass_fail == STATUS_FAIL:
    return STANDING_FAIL
  if gpa >= GPA_DISTINCTION:
    return STANDING_DISTINCTION
  if gpa >= GPA_FIRST_CLASS:
    return STANDING_FIRST_CLASS
  if gpa >= GPA_PASS:
    return STANDING_PASS
  return STANDING_FAIL


def evaluate_grades(marks: List[float]) -> Tuple[float, str, str, str]:
  """
  Compute GPA, letter grade, pass/fail, and academic standing from marks.

  Args:
    marks: List of subject percentage marks.

  Returns:
    Tuple of (gpa, letter_grade, pass_fail, academic_standing).
  """
  gpa = marks_to_gpa(marks)
  average = sum(marks) / len(marks)
  letter = average_mark_to_letter(average)
  pass_fail = determine_pass_fail(average)
  standing = determine_academic_standing(gpa, pass_fail)
  return gpa, letter, pass_fail, standing


def register_student(
  student_id: str,
  name: str,
  age: int,
  department: str,
  subject_marks: List[float],
  room_type: str = "double",
) -> Student:
  """
  Validate inputs and create a fully evaluated Student instance.

  Args:
    student_id: Unique identifier.
    name: Full name.
    age: Student age in years.
    department: Academic department name.
    subject_marks: List of percentage marks per subject.
    room_type: Hostel room type for fee calculation.

  Returns:
    Student with GPA and standing fields populated.

  Raises:
    RegistrationError: On validation failure.
  """
  validate_name(name)
  validate_age(age)
  validate_marks(subject_marks)

  if not department or not department.strip():
    raise RegistrationError("Department cannot be empty.")

  gpa, letter, pass_fail, standing = evaluate_grades(subject_marks)

  return Student(
    student_id=student_id.strip(),
    name=name.strip(),
    age=age,
    department=department.strip(),
    subject_marks=list(subject_marks),
    gpa=gpa,
    letter_grade=letter,
    pass_fail=pass_fail,
    academic_standing=standing,
    room_type=room_type.strip().lower(),
  )


def format_registration_summary(student: Student) -> str:
  """Return a formatted multi-line registration summary."""
  marks_str = ", ".join(f"{m:.1f}" for m in student.subject_marks)
  lines = [
    f"Registered: {student.name} ({student.student_id})",
    f"  Department : {student.department}",
    f"  Age        : {student.age}",
    f"  Marks      : [{marks_str}]",
    f"  GPA        : {student.gpa:.2f} / 10",
    f"  Grade      : {student.letter_grade}",
    f"  Status     : {student.pass_fail}",
    f"  Standing   : {student.academic_standing}",
  ]
  return "\n".join(lines)
