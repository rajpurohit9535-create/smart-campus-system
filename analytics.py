"""Student performance analytics using NumPy, Pandas, and Matplotlib."""

import os
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from models import Student
from records import StudentRecordStore

# Output paths
DATA_DIR = "data"
CHART_DEPT_BAR = "gpa_by_department.png"
CHART_GPA_HIST = "gpa_distribution.png"
CHART_GRADE_PIE = "grade_distribution.png"

# Grade categories for pie chart
GRADE_CATEGORIES = ["A+", "A", "B", "C", "D", "F"]


def students_to_dataframe(students: List[Student]) -> pd.DataFrame:
  """
  Convert student records to a Pandas DataFrame.

  Args:
    students: List of Student instances.

  Returns:
    DataFrame with core academic columns.
  """
  records = [
    {
      "student_id": s.student_id,
      "name": s.name,
      "department": s.department,
      "gpa": s.gpa,
      "letter_grade": s.letter_grade,
      "academic_standing": s.academic_standing,
      "pass_fail": s.pass_fail,
    }
    for s in students
  ]
  return pd.DataFrame(records)


def numpy_gpa_statistics(gpas: np.ndarray) -> Dict[str, float]:
  """
  Compute descriptive statistics on GPA values using NumPy.

  Args:
    gpas: One-dimensional array of GPA values.

  Returns:
    Dictionary with mean, median, std, min, max.
  """
  return {
    "mean": float(np.mean(gpas)),
    "median": float(np.median(gpas)),
    "std": float(np.std(gpas)),
    "min": float(np.min(gpas)),
    "max": float(np.max(gpas)),
  }


def department_average_gpa(df: pd.DataFrame) -> pd.Series:
  """
  Group students by department and compute mean GPA.

  Args:
    df: Student DataFrame with 'department' and 'gpa' columns.

  Returns:
    Series indexed by department.
  """
  return df.groupby("department", sort=True)["gpa"].mean()


def grade_category_counts(df: pd.DataFrame) -> Dict[str, int]:
  """Count students in each letter-grade category."""
  counts = {grade: 0 for grade in GRADE_CATEGORIES}
  for grade in df["letter_grade"]:
    if grade in counts:
      counts[grade] += 1
  return counts


def _save_department_bar_chart(dept_avg: pd.Series, output_dir: str) -> str:
  """Create and save bar chart of average GPA per department."""
  fig, ax = plt.subplots(figsize=(8, 5))
  dept_avg.plot(kind="bar", ax=ax, color="steelblue", edgecolor="black")
  ax.set_title("Average GPA by Department")
  ax.set_xlabel("Department")
  ax.set_ylabel("Average GPA")
  ax.set_ylim(0, 10)
  ax.tick_params(axis="x", rotation=45)
  plt.tight_layout()
  path = os.path.join(output_dir, CHART_DEPT_BAR)
  fig.savefig(path, dpi=120)
  plt.close(fig)
  return path


def _save_gpa_histogram(gpas: np.ndarray, output_dir: str) -> str:
  """Create and save histogram of student GPA distribution."""
  fig, ax = plt.subplots(figsize=(8, 5))
  ax.hist(gpas, bins=10, range=(0, 10), color="seagreen", edgecolor="black")
  ax.set_title("Distribution of Student GPAs")
  ax.set_xlabel("GPA (10-point scale)")
  ax.set_ylabel("Number of Students")
  plt.tight_layout()
  path = os.path.join(output_dir, CHART_GPA_HIST)
  fig.savefig(path, dpi=120)
  plt.close(fig)
  return path


def _save_grade_pie_chart(counts: Dict[str, int], output_dir: str) -> str:
  """Create and save pie chart of grade category proportions."""
  labels = [g for g in GRADE_CATEGORIES if counts.get(g, 0) > 0]
  sizes = [counts[g] for g in labels]
  if not sizes:
    labels = ["No data"]
    sizes = [1]

  fig, ax = plt.subplots(figsize=(7, 7))
  ax.pie(sizes, labels=labels, autopct="%1.1f%%", startangle=90)
  ax.set_title("Students by Letter Grade")
  path = os.path.join(output_dir, CHART_GRADE_PIE)
  fig.savefig(path, dpi=120)
  plt.close(fig)
  return path


def format_analytics_summary(
  stats: Dict[str, float],
  dept_avg: pd.Series,
  grade_counts: Dict[str, int],
  student_count: int,
) -> str:
  """Format analytics results as a console table."""
  lines = [
    "=" * 52,
    "STUDENT PERFORMANCE ANALYTICS SUMMARY",
    "=" * 52,
    f"Total students analysed : {student_count}",
    "",
    "GPA Statistics (NumPy)",
    f"  {'Metric':<12} {'Value':>10}",
    f"  {'-' * 24}",
    f"  {'Mean':<12} {stats['mean']:>10.2f}",
    f"  {'Median':<12} {stats['median']:>10.2f}",
    f"  {'Std Dev':<12} {stats['std']:>10.2f}",
    f"  {'Minimum':<12} {stats['min']:>10.2f}",
    f"  {'Maximum':<12} {stats['max']:>10.2f}",
    "",
    "Average GPA by Department (Pandas)",
    f"  {'Department':<20} {'Avg GPA':>10}",
    f"  {'-' * 32}",
  ]
  for dept, avg in dept_avg.items():
    lines.append(f"  {dept:<20} {avg:>10.2f}")

  lines.extend(["", "Grade Category Counts", f"  {'Grade':<8} {'Count':>8}"])
  lines.append(f"  {'-' * 18}")
  for grade in GRADE_CATEGORIES:
    lines.append(f"  {grade:<8} {grade_counts.get(grade, 0):>8}")
  lines.append("=" * 52)
  return "\n".join(lines)


def run_analytics(
  store: StudentRecordStore, output_dir: str = "data"
) -> Tuple[str, List[str]]:
  """
  Run full analytics pipeline and save three PNG charts.

  Args:
    store: Student record store.
    output_dir: Directory for chart output.

  Returns:
    Tuple of (summary text, list of saved chart paths).

  Raises:
    ValueError: If no students are available for analysis.
  """
  students = store.all_students()
  if not students:
    raise ValueError("No student records available for analytics.")

  os.makedirs(output_dir, exist_ok=True)
  df = students_to_dataframe(students)
  gpas = np.array([s.gpa for s in students], dtype=float)
  stats = numpy_gpa_statistics(gpas)
  dept_avg = department_average_gpa(df)
  grade_counts = grade_category_counts(df)

  chart_paths = [
    _save_department_bar_chart(dept_avg, output_dir),
    _save_gpa_histogram(gpas, output_dir),
    _save_grade_pie_chart(grade_counts, output_dir),
  ]

  summary = format_analytics_summary(
    stats, dept_avg, grade_counts, len(students)
  )
  return summary, chart_paths
