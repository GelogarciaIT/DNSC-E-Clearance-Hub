
import csv
import io
import json
import xml.etree.ElementTree as ET

from database.db import get_connection


def get_registrar_students():
    """Retrieve student records for Registrar exports."""

    connection = get_connection()
    connection.row_factory = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                student_no,
                first_name,
                last_name,
                program,
                year_level,
                email,
                status
            FROM students
            ORDER BY student_no
        """)

        columns = [
            "student_no",
            "first_name",
            "last_name",
            "program",
            "year_level",
            "email",
            "status"
        ]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()


def protect_csv_value(value):
    """Prevent spreadsheet formula execution in exported text values."""

    if value is None:
        return ""

    text_value = str(value)
    check_value = text_value.lstrip(" \t\r\n")

    if check_value.startswith(("=", "+", "-", "@")):
        return "'" + text_value

    return text_value


def export_students_csv():
    students = get_registrar_students()

    output = io.StringIO()
    fieldnames = [
        "student_no",
        "first_name",
        "last_name",
        "program",
        "year_level",
        "email",
        "status"
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for student in students:
        safe_student = {
            field: (
                student[field]
                if field == "year_level"
                else protect_csv_value(student[field])
            )
            for field in fieldnames
        }

        writer.writerow(safe_student)

    return output.getvalue()


def export_students_json():
    students = get_registrar_students()

    return json.dumps(
        students,
        indent=4,
        ensure_ascii=False
    )


def export_students_xml():
    students = get_registrar_students()

    root = ET.Element("students")

    for student in students:
        student_element = ET.SubElement(root, "student")

        for field, value in student.items():
            element = ET.SubElement(student_element, field)
            element.text = "" if value is None else str(value)

    return ET.tostring(
        root,
        encoding="utf-8",
        xml_declaration=True
    )
