"""Course catalog and enrollment management."""

from typing import Dict, List, Optional, Tuple

from models import Course, Student

# Minimum courses in catalog
MIN_CATALOG_SIZE = 6


class EnrollmentError(ValueError):
  """Raised when enrollment or drop operations fail."""


def build_default_courses() -> Dict[str, Course]:
  """
  Create the default course catalog with at least six courses.

  Returns:
    Dictionary mapping course code to Course instance.
  """
  catalog_specs = [
    ("CS101", "Introduction to Programming", 4, 40, []),
    ("CS201", "Data Structures", 4, 35, ["CS101"]),
    ("CS301", "Database Systems", 3, 30, ["CS201"]),
    ("MA101", "Calculus I", 3, 50, []),
    ("MA201", "Linear Algebra", 3, 40, ["MA101"]),
    ("PH101", "Physics Fundamentals", 4, 45, []),
    ("EC101", "Microeconomics", 3, 40, []),
    ("EN101", "Technical Communication", 2, 60, []),
  ]
  return {
    code: Course(
      code=code,
      name=name,
      credits=credits,
      max_capacity=capacity,
      prerequisites=list(prereqs),
    )
    for code, name, credits, capacity, prereqs in catalog_specs
  }


class EnrollmentManager:
  """Manages course catalog and student enrollments."""

  def __init__(self, courses: Optional[Dict[str, Course]] = None) -> None:
    """
    Initialize with an optional pre-built course catalog.

    Args:
      courses: Mapping of course code to Course; uses defaults if None.
    """
    self.courses: Dict[str, Course] = courses or build_default_courses()
    if len(self.courses) < MIN_CATALOG_SIZE:
      raise EnrollmentError(
        f"Catalog must contain at least {MIN_CATALOG_SIZE} courses."
      )

  def list_courses(self) -> List[Course]:
    """Return all courses sorted by code."""
    return sorted(self.courses.values(), key=lambda c: c.code)

  def get_course(self, course_code: str) -> Optional[Course]:
    """Retrieve a course by code, or None if not found."""
    return self.courses.get(course_code.upper())

  def _student_has_prerequisites(
    self, student: Student, course: Course
  ) -> bool:
    """Return True if the student has completed all prerequisites."""
    completed = set(student.enrolled_course_codes)
    return all(prereq in completed for prereq in course.prerequisites)

  def enroll(self, student: Student, course_code: str) -> str:
    """
    Enroll a student in a course after validation.

    Args:
      student: Student instance to enroll.
      course_code: Target course code.

    Returns:
      Success message string.

    Raises:
      EnrollmentError: On validation or capacity failure.
    """
    code = course_code.upper().strip()
    course = self.get_course(code)
    if course is None:
      raise EnrollmentError(f"Course '{code}' not found.")

    if code in student.enrolled_course_codes:
      raise EnrollmentError(
        f"Student {student.student_id} is already enrolled in {code}."
      )

    if course.is_full():
      raise EnrollmentError(f"Course {code} is at full capacity.")

    if not self._student_has_prerequisites(student, course):
      missing = [
        p for p in course.prerequisites if p not in student.enrolled_course_codes
      ]
      raise EnrollmentError(
        f"Missing prerequisites for {code}: {', '.join(missing)}"
      )

    course.enrolled_student_ids.add(student.student_id)
    student.enrolled_course_codes.append(code)
    return f"Enrolled {student.name} in {code} ({course.name})."

  def drop(self, student: Student, course_code: str) -> str:
    """
    Drop a student from a course.

    Args:
      student: Student instance.
      course_code: Course to drop.

    Returns:
      Success message string.

    Raises:
      EnrollmentError: If not enrolled or course unknown.
    """
    code = course_code.upper().strip()
    if code not in student.enrolled_course_codes:
      raise EnrollmentError(
        f"Student {student.student_id} is not enrolled in {code}."
      )

    course = self.get_course(code)
    if course is None:
      raise EnrollmentError(f"Course '{code}' not found.")

    student.enrolled_course_codes.remove(code)
    course.enrolled_student_ids.discard(student.student_id)
    return f"Dropped {student.name} from {code}."

  def get_enrolled_courses(self, student: Student) -> List[Course]:
    """Return Course objects for all courses the student is enrolled in."""
    return [
      self.courses[code]
      for code in student.enrolled_course_codes
      if code in self.courses
    ]

  def total_credits(self, student: Student) -> int:
    """Sum credit hours for the student's current enrollments."""
    return sum(c.credits for c in self.get_enrolled_courses(student))

  def format_enrollment_summary(self, student: Student) -> str:
    """Return a formatted summary of the student's enrollments."""
    courses = self.get_enrolled_courses(student)
    if not courses:
      return f"{student.name} ({student.student_id}) has no course enrollments."

    lines = [
      f"Enrollments for {student.name} ({student.student_id}):",
      f"{'Code':<8} {'Name':<30} {'Credits':>7}",
      "-" * 48,
    ]
    for course in courses:
      lines.append(
        f"{course.code:<8} {course.name:<30} {course.credits:>7}"
      )
    lines.append("-" * 48)
    lines.append(f"Total credit load: {self.total_credits(student)}")
    return "\n".join(lines)

  def format_catalog_table(self) -> str:
    """Return a formatted table of all courses."""
    lines = [
      f"{'Code':<8} {'Name':<28} {'Cr':>3} {'Seats':>10} {'Prerequisites'}",
      "-" * 70,
    ]
    for course in self.list_courses():
      prereq = ", ".join(course.prerequisites) or "—"
      seats = f"{len(course.enrolled_student_ids)}/{course.max_capacity}"
      lines.append(
        f"{course.code:<8} {course.name:<28} {course.credits:>3} "
        f"{seats:>10} {prereq}"
      )
    return "\n".join(lines)
