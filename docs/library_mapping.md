# Library XML Data Mapping Specification
## DNSC E-Clearance Hub

## 1. Source Information

- **Source system:** DNSC Library
- **Source file:** `library_export_2026-11-20.xml`
- **Source format:** XML
- **XML root element:** `borrowers`
- **XML record element:** `borrower`
- **Total source records:** 29
- **Target system:** DNSC E-Clearance Hub
- **Target database table:** `library_records`

## 2. XML Structure Validation

The importer requires:

- Root element named `borrowers`.
- Root attributes exactly `exported` and `branch`.
- Record elements named `borrower`.
- Each borrower record must have exactly one `card` attribute.
- Each record must contain exactly the required eight fields.
- Unexpected or missing fields are rejected.
- Nested elements and attributes inside individual field elements are not allowed.

Required fields:

`name`, `studentNo`, `program`, `yearLevel`, `email`, `lastBorrowed`, `unreturnedBooks`, `unpaidFines`

## 3. Source-to-Target Field Mapping

| Library XML Field | Hub Field / Use | Transformation / Validation |
|---|---|---|
| card attribute | Source record identifier | Must match `LIB-` followed by four digits |
| name | Student identity | Must contain a comma; full name must not be assumed to be strictly validated |
| studentNo | student_no | Must match YYYY-NNNNN and exist in Registrar masterlist |
| program | Registrar program comparison | Translated using the program mapping table and must match the Registrar program code |
| yearLevel | year_level | Must be an integer from 1 to 4 |
| email | email | Must match the importer's email validation pattern |
| lastBorrowed | last_borrowed | Must be a valid MM/DD/YYYY date |
| unreturnedBooks | unreturned_books | Must be a nonnegative integer |
| unpaidFines | unpaid_fines | Must be finite and nonnegative decimal |

## 4. Program Code Translation

| Library Code | Registrar Code |
|---|---|
| BSA | AGRI |
| BSED-MATH | EDMATH |
| BSCRIM | CRIM |
| BSIT | IT |
| BSIS | IS |

The translated program code must match the student's program code in the Registrar masterlist.

## 5. Record Validation and Rejection Conditions

A Library record is rejected when:

1. The card identifier does not match `LIB-NNNN`.
2. The student number does not match YYYY-NNNNN.
3. The student number is duplicated in the imported Library records.
4. The student does not exist in the Registrar masterlist.
5. The name does not contain a comma.
6. The program code is not in the translation table.
7. The translated program does not match the Registrar program.
8. The year level is not an integer from 1 to 4.
9. The email does not match the required email pattern.
10. The last-borrowed date is invalid or does not follow MM/DD/YYYY.
11. The unreturned book count is invalid or negative.
12. The unpaid fine is invalid, negative, or non-finite.

## 6. Database Mapping and Clearance Status

Accepted Library records are saved to:

`staging/library_accepted.json`

The database adapter maps:

- `studentNo` → `library_records.student_no`
- `unreturnedBooks` → `library_records.unreturned_books`
- `unpaidFines` → `library_records.unpaid_fines`
- Active configured clearance term → `library_records.term`

The adapter derives the Library clearance status:

- **HOLD:** At least one unreturned book or unpaid fine exists.
- **CLEARED:** No unreturned books and no unpaid fines exist.

Records are inserted or updated using the unique combination of student number and academic term.

## 7. Known Data Issues

| Record / Student | Observed Issue |
|---|---|
| LIB-0026 | Invalid name format; student not found in Registrar |
| LIB-0027 | Invalid student number format |
| LIB-0028 | Student not found in Registrar; unknown program code; invalid date |
| LIB-0029 | Duplicate student; negative or non-finite fine |
| 2025-77777 | Student not found in Registrar |
| 2024-99999 | Student not found in Registrar |

## 8. LOA Policy

The clearance engine marks students with LOA status as `NOT_APPLICABLE` for active clearance processing.

Existing office records and holds are retained for review when the student returns.

The Library importer itself reports the LOA condition; the final clearance status is handled by the clearance engine.

## 9. Rejection Handling

Rejected records are saved to:

`rejects/library_rejects.csv`

The rejection log contains the following fields:

- `import_timestamp` – date and time when the rejection was logged, using `YYYY-MM-DD HH:MM:SS`.
- `card` – Library card identifier from the source XML.
- `studentNo` – student number from the source record.
- `name` – student name from the source record.
- `rejection_reason` – validation errors associated with the rejected record.

Multiple validation errors for a record are combined into the rejection reason.

The card attribute serves as the source record identifier.

New rejection entries are appended to the CSV instead of overwriting previous entries. This preserves rejection history across import runs.

Historical entries created before timestamp tracking was implemented use `LEGACY` in the `import_timestamp` field because their original timestamps were unavailable.

The logger creates the CSV header when the file is missing or empty. Empty rejection lists do not add unnecessary data rows.

## 10. Security and Integrity

Before processing Library XML records, the importer verifies the XML manifest and file hash through the manifest verification script.

The importer requires the `STARTER_HMAC_KEY` environment variable.

If verification fails, the Library import is stopped before XML record processing.

## 11. Transaction and Import Behavior

1. The Library importer verifies the manifest.
2. It retrieves the Registrar masterlist.
3. It parses and validates the XML records.
4. Rejected records are saved to the rejection CSV.
5. Accepted records are saved to staging JSON.
6. The main automation loads and validates staging records.
7. Library records are inserted or updated in the database transaction.
8. Database changes are committed only if all import operations succeed.
9. Source files are archived only after a successful database commit.

