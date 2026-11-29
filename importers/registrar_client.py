
import json
import os
import time

from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import re


REGISTRAR_API_URL = os.environ.get(
    "REGISTRAR_API_URL",
    "http://127.0.0.1:8001/api/v1"
)

REGISTRAR_API_KEY = os.environ.get("REGISTRAR_API_KEY")

TIMEOUT_SECONDS = 5
MAX_RETRIES = 3
PAGE_SIZE = 20
ALLOWED_RESPONSE_FIELDS = {
    "page",
    "size",
    "total",
    "has_next",
    "data"
}

ALLOWED_STUDENT_FIELDS = {
    "student_id",
    "last_name",
    "first_name",
    "middle_initial",
    "program_code",
    "program_name",
    "year_level",
    "email",
    "status"
}


class RegistrarAPIError(Exception):
    """Raised when the Registrar API request fails."""


def fetch_registrar_students():
    """Retrieve all Registrar students through the REST API."""

    if not REGISTRAR_API_KEY:
        raise RegistrarAPIError(
            "REGISTRAR_API_KEY environment variable is not configured."
        )

    students = []
    page = 1

    while True:

        params = urlencode({
            "page": page,
            "size": PAGE_SIZE
        })

        request = Request(
            f"{REGISTRAR_API_URL}/students?{params}",
            headers={
                "X-API-Key": REGISTRAR_API_KEY,
                "Accept": "application/json"
            },
            method="GET"
        )

        # Request Registrar API with automatic retries
        for attempt in range(MAX_RETRIES + 1):

            try:
                with urlopen(
                    request,
                    timeout=TIMEOUT_SECONDS
                ) as response:

                    raw_data = response.read()

                break

            except HTTPError as error:

                # Handle client errors (400-499)
                if 400 <= error.code < 500:
                    raise RegistrarAPIError(
                        f"Registrar client error: HTTP {error.code}."
                    ) from error

                # Handle server errors (500-599)
                if 500 <= error.code < 600:

                    if attempt < MAX_RETRIES:

                        try:
                            wait_seconds = int(
                                error.headers.get("Retry-After", "2")
                            )
                        except (ValueError, TypeError):
                            wait_seconds = 2

                        wait_seconds = max(
                            1,
                            min(wait_seconds, 10)
                        )

                        print(
                            f"Registrar server error HTTP {error.code}. "
                            f"Retrying in {wait_seconds} seconds... "
                            f"Attempt {attempt + 1}/{MAX_RETRIES}"
                        )

                        time.sleep(wait_seconds)
                        continue

                    raise RegistrarAPIError(
                        f"Registrar server error: HTTP {error.code} "
                        f"after {MAX_RETRIES} retries."
                    ) from error

                raise RegistrarAPIError(
                    f"Unexpected Registrar HTTP error: {error.code}."
                ) from error

            except URLError as error:
                if isinstance(error.reason, TimeoutError):
                    raise RegistrarAPIError(
                        "Registrar API request timed out."
                    ) from error

                raise RegistrarAPIError(
                    f"Registrar connection failed: {error.reason}"
                ) from error

            except TimeoutError as error:
                raise RegistrarAPIError(
                    "Registrar API request timed out."
                ) from error

        # Validate JSON response
        try:
            data = json.loads(raw_data.decode("utf-8"))

        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise RegistrarAPIError(
                "Registrar API returned invalid JSON."
            ) from error

        if not isinstance(data, dict):
            raise RegistrarAPIError(
                "Registrar API returned an invalid response structure."
            )

        # Reject missing or unauthorized response fields
        if set(data.keys()) != ALLOWED_RESPONSE_FIELDS:
            raise RegistrarAPIError(
                "Registrar API returned unsupported or missing response fields."
            )

        # Validate pagination values
        if (
            not isinstance(data["page"], int)
            or isinstance(data["page"], bool)
            or data["page"] < 1
        ):
            raise RegistrarAPIError(
                "Registrar API returned an invalid page value."
            )

        if (
            not isinstance(data["size"], int)
            or isinstance(data["size"], bool)
            or data["size"] < 1
        ):
            raise RegistrarAPIError(
                "Registrar API returned an invalid page size."
            )

        if (
            not isinstance(data["total"], int)
            or isinstance(data["total"], bool)
            or data["total"] < 0
        ):
            raise RegistrarAPIError(
                "Registrar API returned an invalid total value."
            )

        records = data.get("data")

        if not isinstance(records, list):
            raise RegistrarAPIError(
                "Registrar API response is missing its student data list."
            )

        # Validate and collect student records
        
        # Validate and collect student records
        for student in records:

            if not isinstance(student, dict):
                raise RegistrarAPIError(
                    "Registrar API returned an invalid student record."
                )

            # Reject missing or unauthorized student fields
            if set(student.keys()) != ALLOWED_STUDENT_FIELDS:
                raise RegistrarAPIError(
                    "Registrar API returned unsupported or missing student fields."
                )

            # Validate text fields
            text_fields = [
                "student_id",
                "last_name",
                "first_name",
                "program_code",
                "program_name",
                "email",
                "status"
            ]

            for field in text_fields:
                if (
                    not isinstance(student[field], str)
                    or not student[field].strip()
                ):
                    raise RegistrarAPIError(
                        f"Registrar API returned an invalid {field}."
                    )

            # Validate student number format
            if not re.fullmatch(r"\d{4}-\d{5}", student["student_id"]):
                raise RegistrarAPIError(
                    "Registrar API returned an invalid student_id format."
                )

            # Validate middle initial
            if not isinstance(student["middle_initial"], str):
                raise RegistrarAPIError(
                    "Registrar API returned an invalid middle_initial."
                )

            # Validate year level
            if (
                not isinstance(student["year_level"], int)
                or isinstance(student["year_level"], bool)
                or student["year_level"] < 1
            ):
                raise RegistrarAPIError(
                    "Registrar API returned an invalid year_level."
                )

            students.append(student)


        # Check pagination
        has_next = data.get("has_next")

        if not isinstance(has_next, bool):
            raise RegistrarAPIError(
                "Registrar API response has an invalid has_next value."
            )

        if not has_next:
            break

        page += 1

    # Convert student list into dictionary
    registrar_students = {
        student["student_id"]: student
        for student in students
    }

    print(
        "Registrar API students loaded:",
        len(registrar_students)
    )

    return registrar_students
