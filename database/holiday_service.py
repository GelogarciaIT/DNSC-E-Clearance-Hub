
import json
from datetime import date, timedelta
from urllib.error import URLError
from urllib.request import Request, urlopen
from functools import lru_cache

HOLIDAY_API_URL = (
    "https://date.nager.at/api/v3/PublicHolidays/{year}/PH"
)

TIMEOUT_SECONDS = 10


class HolidayAPIError(Exception):
    """Raised when the Philippine holiday API request fails."""

@lru_cache(maxsize=10)
def get_philippine_holidays(year):
    """Retrieve Philippine public holidays for a given year."""

    url = HOLIDAY_API_URL.format(year=year)

    request = Request(
        url,
        headers={"Accept": "application/json"},
        method="GET"
    )

    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw_data = response.read().decode("utf-8")

        data = json.loads(raw_data)

    except (URLError, TimeoutError) as error:
        raise HolidayAPIError(
            f"Unable to connect to holiday API: {error}"
        ) from error

    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise HolidayAPIError(
            "Holiday API returned invalid JSON."
        ) from error

    if not isinstance(data, list):
        raise HolidayAPIError(
            "Holiday API returned an invalid response."
        )

    holidays = set()

    for item in data:
        if not isinstance(item, dict):
            raise HolidayAPIError("Invalid holiday record.")

        holiday_date = item.get("date")

        if not isinstance(holiday_date, str):
            raise HolidayAPIError("Holiday record has no valid date.")

        try:
            holidays.add(date.fromisoformat(holiday_date))
        except ValueError as error:
            raise HolidayAPIError(
                f"Invalid holiday date: {holiday_date}"
            ) from error

    return holidays


def calculate_clearance_deadline(start_date, working_days):
    """
    Calculate a deadline by counting working days.

    Saturdays, Sundays, and Philippine public holidays are excluded.
    The starting date is not counted.
    """

    if not isinstance(start_date, date):
        raise ValueError("start_date must be a date.")

    if not isinstance(working_days, int) or isinstance(working_days, bool):
        raise ValueError("working_days must be an integer.")

    if working_days < 0:
        raise ValueError("working_days cannot be negative.")

    end_date = start_date + timedelta(days=working_days + 14)

    holidays = set()

    for year in range(start_date.year, end_date.year + 1):
        holidays.update(get_philippine_holidays(year))

    current_date = start_date
    counted_days = 0

    while counted_days < working_days:
        current_date += timedelta(days=1)

        if current_date.weekday() >= 5:
            continue

        if current_date in holidays:
            continue

        counted_days += 1

    return current_date
