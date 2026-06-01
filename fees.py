"""Fee calculation functions for campus billing."""

from typing import Dict

from models import Student

# Tuition defaults
DEFAULT_RATE_PER_CREDIT = 1500.0

# Hostel fees by room type
HOSTEL_FEE_SINGLE = 45000.0
HOSTEL_FEE_DOUBLE = 32000.0
HOSTEL_FEE_TRIPLE = 24000.0

# Miscellaneous fees
LIBRARY_FEE = 2000.0
LAB_FEE = 3500.0
SPORTS_FEE = 1500.0

# Scholarship GPA thresholds and discount rates
SCHOLARSHIP_GPA_HIGH = 8.5
SCHOLARSHIP_GPA_MID = 7.5
SCHOLARSHIP_RATE_HIGH = 0.10
SCHOLARSHIP_RATE_MID = 0.05

VALID_ROOM_TYPES = {"single", "double", "triple"}


def calculate_tuition(credits: int, rate_per_credit: float) -> float:
  """
  Compute tuition from enrolled credits and per-credit rate.

  Args:
    credits: Total credit hours enrolled.
    rate_per_credit: Fee per credit hour.

  Returns:
    Tuition amount as float.
  """
  if credits < 0:
    raise ValueError("Credits cannot be negative.")
  if rate_per_credit < 0:
    raise ValueError("Rate per credit cannot be negative.")
  return float(credits * rate_per_credit)


def calculate_hostel_fee(room_type: str) -> float:
  """
  Return hostel fee for the given room type.

  Args:
    room_type: One of 'single', 'double', or 'triple'.

  Returns:
    Hostel fee amount.

  Raises:
    ValueError: If room_type is not recognized.
  """
  room = room_type.strip().lower()
  fee_map = {
    "single": HOSTEL_FEE_SINGLE,
    "double": HOSTEL_FEE_DOUBLE,
    "triple": HOSTEL_FEE_TRIPLE,
  }
  if room not in fee_map:
    raise ValueError(
      f"Invalid room type '{room_type}'. "
      f"Choose from: {', '.join(sorted(VALID_ROOM_TYPES))}."
    )
  return fee_map[room]


def apply_scholarship(total: float, gpa: float) -> float:
  """
  Apply GPA-based scholarship discount to a fee total.

  Args:
    total: Pre-discount total fee.
    gpa: Student GPA on a 10-point scale.

  Returns:
    Discounted total (10% off for GPA >= 8.5, 5% for >= 7.5).
  """
  if total < 0:
    raise ValueError("Total fee cannot be negative.")
  if gpa >= SCHOLARSHIP_GPA_HIGH:
    return round(total * (1 - SCHOLARSHIP_RATE_HIGH), 2)
  if gpa >= SCHOLARSHIP_GPA_MID:
    return round(total * (1 - SCHOLARSHIP_RATE_MID), 2)
  return round(total, 2)


def scholarship_label(gpa: float) -> str:
  """Return a human-readable scholarship description for a GPA."""
  if gpa >= SCHOLARSHIP_GPA_HIGH:
    return f"{int(SCHOLARSHIP_RATE_HIGH * 100)}% (GPA >= {SCHOLARSHIP_GPA_HIGH})"
  if gpa >= SCHOLARSHIP_GPA_MID:
    return f"{int(SCHOLARSHIP_RATE_MID * 100)}% (GPA >= {SCHOLARSHIP_GPA_MID})"
  return "None"


def calculate_total_fee(
  student: Student,
  credits: int,
  rate_per_credit: float = DEFAULT_RATE_PER_CREDIT,
) -> Dict[str, float]:
  """
  Build an itemized fee breakdown for a student.

  Args:
    student: Student instance (GPA and room_type used).
    credits: Total enrolled credit hours.
    rate_per_credit: Tuition rate per credit.

  Returns:
    Dictionary with itemized amounts and final total after scholarship.
  """
  tuition = calculate_tuition(credits, rate_per_credit)
  hostel = calculate_hostel_fee(student.room_type)
  subtotal = tuition + hostel + LIBRARY_FEE + LAB_FEE + SPORTS_FEE
  discounted = apply_scholarship(subtotal, student.gpa)
  discount_amount = subtotal - discounted

  return {
    "tuition": round(tuition, 2),
    "hostel": round(hostel, 2),
    "library": LIBRARY_FEE,
    "lab": LAB_FEE,
    "sports": SPORTS_FEE,
    "subtotal": round(subtotal, 2),
    "scholarship_discount": round(discount_amount, 2),
    "total": discounted,
  }


def format_fee_breakdown(student: Student, breakdown: Dict[str, float]) -> str:
  """Format fee breakdown as a readable string."""
  lines = [
    f"Fee Statement — {student.name} ({student.student_id})",
    f"  GPA: {student.gpa:.2f}  |  Scholarship: {scholarship_label(student.gpa)}",
    "-" * 42,
    f"  Tuition       : Rs.{breakdown['tuition']:>11,.2f}",
    f"  Hostel ({student.room_type}) : Rs.{breakdown['hostel']:>11,.2f}",
    f"  Library       : Rs.{breakdown['library']:>11,.2f}",
    f"  Lab           : Rs.{breakdown['lab']:>11,.2f}",
    f"  Sports        : Rs.{breakdown['sports']:>11,.2f}",
    "-" * 42,
    f"  Subtotal      : Rs.{breakdown['subtotal']:>11,.2f}",
    f"  Discount      : Rs.{breakdown['scholarship_discount']:>11,.2f}",
    f"  TOTAL DUE     : Rs.{breakdown['total']:>11,.2f}",
  ]
  return "\n".join(lines)
