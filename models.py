"""Data models for the Smart Campus Information System."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set


# Grade thresholds (percentage marks)
MARK_A_PLUS = 90
MARK_A = 80
MARK_B = 70
MARK_C = 60
MARK_D = 50

# GPA scale
GPA_SCALE_MAX = 10.0
MARK_TO_GPA_DIVISOR = 10.0


@dataclass
class Student:
  """Represents a registered student with academic metadata."""

  student_id: str
  name: str
  age: int
  department: str
  subject_marks: List[float]
  gpa: float = 0.0
  letter_grade: str = ""
  pass_fail: str = ""
  academic_standing: str = ""
  enrolled_course_codes: List[str] = field(default_factory=list)
  room_type: str = "double"

  def __str__(self) -> str:
    """Human-readable single-line summary."""
    return (
      f"{self.student_id} | {self.name} | {self.department} | "
      f"GPA={self.gpa:.2f} | {self.letter_grade} | {self.academic_standing}"
    )

  def __repr__(self) -> str:
    """Developer-friendly representation."""
    return (
      f"Student(student_id={self.student_id!r}, name={self.name!r}, "
      f"gpa={self.gpa:.2f}, department={self.department!r})"
    )

  def average_mark(self) -> float:
    """Return the arithmetic mean of subject marks."""
    if not self.subject_marks:
      return 0.0
    return sum(self.subject_marks) / len(self.subject_marks)


@dataclass
class Course:
  """Represents a course offering with capacity and prerequisites."""

  code: str
  name: str
  credits: int
  max_capacity: int
  prerequisites: List[str] = field(default_factory=list)
  enrolled_student_ids: Set[str] = field(default_factory=set)

  def __str__(self) -> str:
    """Human-readable course summary."""
    prereq = ", ".join(self.prerequisites) if self.prerequisites else "None"
    return (
      f"{self.code}: {self.name} ({self.credits} cr) "
      f"[{len(self.enrolled_student_ids)}/{self.max_capacity}] prereq: {prereq}"
    )

  def __repr__(self) -> str:
    """Developer-friendly representation."""
    return (
      f"Course(code={self.code!r}, name={self.name!r}, "
      f"credits={self.credits}, enrolled={len(self.enrolled_student_ids)})"
    )

  @property
  def seats_available(self) -> int:
    """Number of remaining seats in the course."""
    return self.max_capacity - len(self.enrolled_student_ids)

  def is_full(self) -> bool:
    """Return True if the course has reached capacity."""
    return len(self.enrolled_student_ids) >= self.max_capacity


@dataclass
class Enrollment:
  """Links a student to a course enrollment record."""

  student_id: str
  course_code: str
  status: str = "active"

  def __str__(self) -> str:
    """Human-readable enrollment summary."""
    return f"Enrollment({self.student_id} -> {self.course_code}, {self.status})"

  def __repr__(self) -> str:
    """Developer-friendly representation."""
    return (
      f"Enrollment(student_id={self.student_id!r}, "
      f"course_code={self.course_code!r}, status={self.status!r})"
    )


def marks_to_gpa(marks: List[float]) -> float:
  """
  Convert a list of percentage marks to a GPA on a 10-point scale.

  Args:
    marks: List of subject marks (0–100).

  Returns:
    GPA value capped at GPA_SCALE_MAX.
  """
  if not marks:
    return 0.0
  average = sum(marks) / len(marks)
  return round(min(average / MARK_TO_GPA_DIVISOR, GPA_SCALE_MAX), 2)


def average_mark_to_letter(average_mark: float) -> str:
  """
  Map an average percentage mark to a letter grade.

  Args:
    average_mark: Mean of subject marks (0–100).

  Returns:
    Letter grade string (A+ through F).
  """
  if average_mark >= MARK_A_PLUS:
    return "A+"
  if average_mark >= MARK_A:
    return "A"
  if average_mark >= MARK_B:
    return "B"
  if average_mark >= MARK_C:
    return "C"
  if average_mark >= MARK_D:
    return "D"
  return "F"


def build_student_dict(student: Student) -> Dict[str, object]:
  """Serialize a Student to a plain dictionary for CSV/JSON export."""
  return {
    "student_id": student.student_id,
    "name": student.name,
    "age": student.age,
    "department": student.department,
    "subject_marks": "|".join(str(m) for m in student.subject_marks),
    "gpa": student.gpa,
    "letter_grade": student.letter_grade,
    "pass_fail": student.pass_fail,
    "academic_standing": student.academic_standing,
    "enrolled_course_codes": "|".join(student.enrolled_course_codes),
    "room_type": student.room_type,
  }
