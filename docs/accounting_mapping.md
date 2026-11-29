# Accounting CSV Data Mapping Specification
## DNSC E-Clearance Hub

## 1. Source Information

- **Source system:** DNSC Accounting Office
- **Source file:** `accounting_balances_2026-11-20.csv`
- **Source format:** CSV
- **Target system:** DNSC E-Clearance Hub
- **Target database table:** `accounting_records`
- **Academic term:** Active clearance term configured by the application

## 2. Source-to-Target Field Mapping

| Accounting CSV Field | Hub Database Field | Transformation / Validation |
|---|---|---|
| StudentNo | student_no | Must match YYYY-NNNNN and exist in the Registrar masterlist |
| Name | Registrar student identity | Must match the Registrar's last name and first name |
| Term | term | Must match the format 1S YYYY-YYYY or 2S YYYY-YYYY and the active clearance term |
| Assessed | assessed | Convert to decimal; must be finite and nonnegative |
| Paid | paid | Convert to decimal; must be finite and nonnegative; cannot exceed Assessed |
| Balance | balance | Convert to decimal; must be finite and nonnegative; must equal Assessed minus Paid |
| LastPaymentDate | last_payment_date | Optional; if provided, must use YYYY-MM-DD format and cannot be a future date |

## 3. CSV Structure Validation

The importer requires exactly these seven headers:

- StudentNo
- Name
- Term
- Assessed
- Paid
- Balance
- LastPaymentDate

The CSV is rejected if it contains:

- Missing columns
- Additional columns
- Duplicate column names
- Rows with missing or extra values

## 4. Record Validation and Rejection Conditions

| Field / Condition | Rejection Rule |
|---|---|
| StudentNo | Invalid if it does not match YYYY-NNNNN |
| StudentNo | Invalid if the student does not exist in the Registrar masterlist |
| StudentNo | Invalid if duplicated within the Accounting CSV |
| Name | Invalid if it does not match the Registrar's name |
| Term | Invalid if it does not match the required academic-term format |
| Assessed | Invalid if nonnumeric, non-finite, or negative |
| Paid | Invalid if nonnumeric, non-finite, or negative |
| Balance | Invalid if nonnumeric, non-finite, or negative |
| Payment amounts | Invalid if Paid exceeds Assessed |
| Balance calculation | Invalid if Balance does not equal Assessed minus Paid |
| LastPaymentDate | Invalid if a nonempty date cannot be parsed or is in the future; empty values are allowed |
| Accounting term | Entire staging import is rejected if its term does not match the active clearance term |

## 5. Common Schema and Database Processing

Accepted CSV records are first saved to:

`staging/accounting_accepted.json`

The main automation script checks that each staging record contains exactly the approved Accounting source fields.

The database adapter maps the accepted source fields into `accounting_records` using parameterized SQL statements.

The adapter converts monetary values into floating-point values before database insertion.

Records are inserted or updated using the unique combination of:

- student_no
- term

If an existing record has the same student number and term, its existing values are updated with the newly imported values. This prevents duplicate records for the same student and academic term.

## 6. Rejection Handling

Rejected Accounting records are saved to:

`rejects/accounting_rejects.csv`

The rejection log contains the following fields:

- `import_timestamp` - Date and time when the rejection was logged, using `YYYY-MM-DD HH:MM:SS`.
- `source_row` - Physical line number of the rejected record in the original Accounting CSV.
- `StudentNo` - Student number from the source record.
- `Name` - Student name from the source record.
- `rejection_reason` - Validation errors associated with the rejected record.

Multiple validation errors for a record are combined into the rejection reason.

New rejection entries are appended instead of overwriting previous entries. This preserves rejection history across import runs.

Historical entries created before timestamp and source-row tracking was implemented use `LEGACY` for `import_timestamp` and an empty `source_row` because those details were not recorded.

The logger creates the CSV header when the file is missing or empty. Empty rejection lists do not add unnecessary data rows.

The internal `_source_row` field is removed from accepted records before they are saved to staging JSON. It is used only for rejection tracking and is not part of the Accounting database mapping.