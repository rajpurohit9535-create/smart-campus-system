"""In-memory student record storage with search and sort."""

from typing import Callable, Dict, List, Optional

from models import Student

# Sort key identifiers
SORT_BY_NAME = "name"
SORT_BY_GPA = "gpa"
SORT_BY_DEPARTMENT = "department"

# Table column widths
COL_ID = 10
COL_NAME = 22
COL_DEPT = 14
COL_GPA = 6
COL_GRADE = 6
COL_STANDING = 14


class DuplicateStudentError(ValueError):
  """Raised when adding a student with an existing ID."""


class RecordNotFoundError(KeyError):
  """Raised when a student ID is not in the store."""


class StudentRecordStore:
  """In-memory dictionary-backed student record repository."""

  def __init__(self) -> None:
    """Initialize an empty student store."""
    self._students: Dict[str, Student] = {}

  def __len__(self) -> int:
    """Return the number of stored students."""
    return len(self._students)

  def all_students(self) -> List[Student]:
    """Return a list of all student objects."""
    return list(self._students.values())

  def get(self, student_id: str) -> Optional[Student]:
    """Retrieve a student by ID, or None if missing."""
    return self._students.get(student_id.strip())

  def add(self, student: Student) -> None:
    """
    Add a new student record.

    Raises:
      DuplicateStudentError: If student_id already exists.
    """
    sid = student.student_id
    if sid in self._students:
      raise DuplicateStudentError(f"Student ID '{sid}' already exists.")
    self._students[sid] = student

  def update(self, student: Student) -> None:
    """
    Replace an existing student record.

    Raises:
      RecordNotFoundError: If student_id is not in the store.
    """
    sid = student.student_id
    if sid not in self._students:
      raise RecordNotFoundError(f"Student ID '{sid}' not found.")
    self._students[sid] = student

  def delete(self, student_id: str) -> Student:
    """
    Remove and return a student record.

    Raises:
      RecordNotFoundError: If student_id is not in the store.
    """
    sid = student_id.strip()
    if sid not in self._students:
      raise RecordNotFoundError(f"Student ID '{sid}' not found.")
    return self._students.pop(sid)

  def contains(self, student_id: str) -> bool:
    """Return True if the student ID exists in the store."""
    return student_id.strip() in self._students

  def search_by_name(self, query: str) -> List[Student]:
    """Partial, case-insensitive name match."""
    q = query.strip().lower()
    return [
      s for s in self._students.values() if q in s.name.lower()
    ]

  def search_by_department(self, department: str) -> List[Student]:
    """Exact department match (case-insensitive)."""
    dept = department.strip().lower()
    return [
      s
      for s in self._students.values()
      if s.department.lower() == dept
    ]

  def search_by_gpa_range(
    self, min_gpa: float, max_gpa: float
  ) -> List[Student]:
    """Return students whose GPA falls within [min_gpa, max_gpa]."""
    return [
      s
      for s in self._students.values()
      if min_gpa <= s.gpa <= max_gpa
    ]

  def sort_students(self, sort_by: str = SORT_BY_NAME) -> List[Student]:
    """
    Return a sorted copy of all students.

    Args:
      sort_by: One of 'name', 'gpa', or 'department'.

    Returns:
      Sorted list of Student instances.
    """
    students = self.all_students()
    key_map: Dict[str, Callable[[Student], object]] = {
      SORT_BY_NAME: lambda s: s.name.lower(),
      SORT_BY_GPA: lambda s: s.gpa,
      SORT_BY_DEPARTMENT: lambda s: (s.department.lower(), s.name.lower()),
    }
    key_func = key_map.get(sort_by, lambda s: s.name.lower())
    reverse = sort_by == SORT_BY_GPA
    return sorted(students, key=key_func, reverse=reverse)

  def bulk_load(self, students: List[Student], replace: bool = False) -> int:
    """
    Load multiple students into the store.

    Args:
      students: List of Student objects.
      replace: If True, overwrite existing IDs; otherwise skip duplicates.

    Returns:
      Number of students loaded.
    """
    loaded = 0
    for student in students:
      sid = student.student_id
      if sid in self._students and not replace:
        continue
      self._students[sid] = student
      loaded += 1
    return loaded


def format_student_table(
  students: List[Student],
  title: str = "Student Records",
  *extra_headers: str,
  **column_overrides: str,
) -> str:
  """
  Format a list of students as an aligned text table.

  Uses *args for optional extra header labels and **kwargs for title override.

  Args:
    students: Students to display.
    title: Table title; overridden by column_overrides['title'] if set.
    extra_headers: Unused extension points for future columns.
    column_overrides: Optional 'title' key to replace default title.

  Returns:
    Formatted table string.
  """
  display_title = column_overrides.get("title", title)
  if not students:
    return f"{display_title}\n(no records to display)"

  header = (
    f"{'ID':<{COL_ID}} {'Name':<{COL_NAME}} {'Department':<{COL_DEPT}} "
    f"{'GPA':>{COL_GPA}} {'Grade':^{COL_GRADE}} {'Standing':<{COL_STANDING}}"
  )
  separator = "-" * (COL_ID + COL_NAME + COL_DEPT + COL_GPA + COL_GRADE + COL_STANDING + 5)
  rows = [
    f"{s.student_id:<{COL_ID}} {s.name:<{COL_NAME}} {s.department:<{COL_DEPT}} "
    f"{s.gpa:>{COL_GPA}.2f} {s.letter_grade:^{COL_GRADE}} {s.academic_standing:<{COL_STANDING}}"
    for s in students
  ]
  if extra_headers:
    header = f"{header}  {' | '.join(extra_headers)}"
  return f"{display_title}\n{header}\n{separator}\n" + "\n".join(rows)
