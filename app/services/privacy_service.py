def mask_student_number(student_no):
    """Mask a student number while preserving its last four characters."""

    if student_no is None:
        return None

    student_no = str(student_no).strip()

    if not student_no:
        return ""

    if len(student_no) <= 4:
        return "*" * len(student_no)

    return "*" * (len(student_no) - 4) + student_no[-4:]
