# R17 - Test Cases and Test Results
## DNSC E-Clearance Hub

**Project:** DNSC E-Clearance Hub  
**Testing evidence collected:** November 2026  
**Environment:** Windows, Python virtual environment, Flask, SQLite  
**Requirement:** R17 - At least 20 documented test cases covering mapping, API, and security.

## 1. Testing scope

Testing covers:
- Import automation and source-file integrity
- Library XML and Accounting CSV validation
- Registrar API integration
- Staging and database processing
- Daily office HOLD reports
- REST API validation and access control

## 2. Test result definitions

| Status | Meaning |
|---|---|
| PASS | The test was executed and the expected result was observed. |
| PASS - Batch Evidence | The result was confirmed through an existing import or report log. |
| NOT RUN | The test has not yet been executed. |

## 3. Test cases and results

| ID | Requirement / Module | Test scenario | Expected result | Actual result / Evidence | Status |
|---|---|---|---|---|---|
| TC-001 | R14 - Manifest | Verify valid Library manifest | Valid signature and file hash are accepted | Library manifest signature and hash were valid in the import log | PASS - Batch Evidence |
| TC-002 | R14 - Manifest | Verify valid Accounting manifest | Valid signature and file hash are accepted | Accounting manifest signature and hash were valid in the import log | PASS - Batch Evidence |
| TC-003 | R14 - Manifest | Modify source CSV without updating its manifest | Import must reject the tampered file | Tampered CSV hash was rejected during manual validation | PASS |
| TC-004 | R11/R14 - Manifest | Add an unsupported manifest field | Manifest must be rejected | Extra manifest field was rejected during manual validation | PASS |
| TC-005 | R9 - Library Importer | Load Library XML source | Valid XML records should be loaded | 29 Library records were loaded | PASS - Batch Evidence |
| TC-006 | R9/R11 - Library Importer | Validate Library records | Valid records should be accepted | 25 of 29 records were accepted | PASS - Batch Evidence |
| TC-007 | R9/R11 - Library Importer | Process invalid Library records | Invalid records should be rejected and logged | 4 records were rejected in the Library rejection log | PASS - Batch Evidence |
| TC-008 | R11 - Library Validation | Validate Library student name format | Invalid name format should be rejected | LIB-0026 was rejected because its name format was invalid | PASS - Batch Evidence |
| TC-009 | R11 - Library Validation | Validate Library student number format | Invalid student number should be rejected | LIB-0027 was rejected for an invalid student number | PASS - Batch Evidence |
| TC-010 | R11 - Library Validation | Validate Registrar membership and program mapping | Unknown students and program codes should be rejected | LIB-0028 was rejected for missing Registrar student and unknown program code | PASS - Batch Evidence |
| TC-011 | R11 - Library Validation | Validate Library date format | Invalid date format should be rejected | LIB-0028 was rejected for an invalid date format | PASS - Batch Evidence |
| TC-012 | R11 - Library Validation | Detect duplicate Library students | Duplicate student records should be rejected | LIB-0029 was rejected for a duplicate student | PASS - Batch Evidence |
| TC-013 | R11 - Library Validation | Validate Library fine amount | Negative or non-finite fines should be rejected | LIB-0029 was rejected because its fine value was invalid | PASS - Batch Evidence |
| TC-014 | R9 - Accounting Importer | Load Accounting CSV source | Valid CSV records should be loaded | 42 Accounting records were loaded | PASS - Batch Evidence |
| TC-015 | R9/R11 - Accounting Importer | Validate Accounting records | Valid records should be accepted | 40 of 42 records were accepted | PASS - Batch Evidence |
| TC-016 | R9/R11 - Accounting Importer | Process invalid Accounting records | Invalid records should be rejected and logged | 2 records were rejected in the Accounting rejection log | PASS - Batch Evidence |
| TC-017 | R11 - Accounting Validation | Validate Registrar student membership | Unknown students should be rejected | Student 2023-55555 was rejected because it was absent from the Registrar masterlist | PASS - Batch Evidence |
| TC-018 | R11 - Accounting Validation | Detect duplicate Accounting records | Duplicate students should be rejected | Student 2024-45481 was rejected for a duplicate row | PASS - Batch Evidence |
| TC-019 | R11 - Accounting Validation | Compare Accounting student name with Registrar | Mismatched names should be rejected | Student 2024-45481 was rejected for a name mismatch | PASS - Batch Evidence |
| TC-020 | R11 - Accounting Validation | Validate Paid and Balance amounts | Invalid monetary values should be rejected | Student 2024-45481 was rejected for invalid Paid and Balance amounts | PASS - Batch Evidence |
| TC-021 | R11 - Accounting Validation | Validate Accounting payment date | Invalid payment dates should be rejected | Student 2024-45481 was rejected for an invalid payment date | PASS - Batch Evidence |
| TC-022 | R5 - Registrar API | Fetch Registrar student records | API should return valid student records | Registrar API returned 40 students | PASS - Batch Evidence |
| TC-023 | R5/R11 - Registrar API | Submit Registrar response with an unsupported field | Response should be rejected | Unauthorized response field was rejected during manual validation | PASS |
| TC-024 | R5 - Registrar API | Simulate temporary HTTP 503 response | Client should retry and recover | Deliberate 503 response was retried and the request recovered | PASS |
| TC-025 | R11 - Staging | Load accepted Library staging JSON | Valid staged records should load | 25 Library staging records loaded | PASS - Batch Evidence |
| TC-026 | R11 - Staging | Load accepted Accounting staging JSON | Valid staged records should load | 40 Accounting staging records loaded | PASS - Batch Evidence |
| TC-027 | R11 - Staging | Add an unsupported field to staging JSON | Record should be rejected | Extra unauthorized staging field was rejected during manual validation | PASS |
| TC-028 | R1 - Database Integration | Commit imported records | Database transaction should commit successfully | Import log recorded a successful database transaction commit | PASS - Batch Evidence |
| TC-029 | R1 - Clearance Processing | Generate clearance records | Clearance records should be generated for imported students | 40 clearance records were generated | PASS - Batch Evidence |
| TC-030 | R1 - File Archiving | Archive source files after successful import | Processed files should be archived | Library and Accounting source files and manifests were archived | PASS - Batch Evidence |
| TC-031 | R2 - Daily HOLD Reports | Generate Library HOLD report | Report should contain only Library HOLD records | 14 records; all had office_status HOLD | PASS |
| TC-032 | R2 - Daily HOLD Reports | Generate Accounting HOLD report | Report should contain only Accounting HOLD records | 21 records; all had office_status HOLD | PASS |
| TC-033 | R2 - Daily HOLD Reports | Generate Student Affairs HOLD report | Report should contain only Student Affairs HOLD records | CSV contained headers and zero data records | PASS |
| TC-034 | R7/R12 - API Security | Access Library API without login | Request should be denied | Unit test returned HTTP 401 | PASS |
| TC-035 | R7/R12 - API Security | Access Accounting API without login | Request should be denied | Unit test returned HTTP 401 | PASS |
| TC-036 | R7/R12 - RBAC | Accounting staff accesses Library API | Cross-office access should be denied | Unit test returned HTTP 403 | PASS |
| TC-037 | R7/R12 - RBAC | Library staff accesses Library API | Authorized access should be allowed | Unit test returned HTTP 200 | PASS |
| TC-038 | R7/R12 - RBAC | Library staff accesses Accounting API | Cross-office access should be denied | Unit test returned HTTP 403 | PASS |
| TC-039 | R7/R12 - RBAC | Accounting staff accesses Accounting API | Authorized access should be allowed | Unit test returned HTTP 200 | PASS |
| TC-040 | R7/R12 - RBAC | Admin accesses both office APIs | Admin access should be allowed | Unit tests returned HTTP 200 for both endpoints | PASS |
| TC-041 | R7 - Library API | Update Library record through API | Update should call the Library service | Unit test verified the Library service call | PASS |
| TC-042 | R7 - Accounting API | Submit Accounting payment through API | Payment should call the Accounting service | Unit test verified the Accounting service call | PASS |
| TC-043 | R11 - API Validation | Send unsupported query parameter | API should return HTTP 400 | GET /api/csrf-token returned 400 with an unsupported-query error | PASS |
| TC-044 | R11 - API Validation | Submit unauthorized JSON field | API should return HTTP 400 | API returned 400 and identified the unsupported field | PASS |
| TC-045 | R11 - API Validation | Omit required JSON fields | API should return HTTP 400 | API returned 400 and identified missing fields | PASS |
| TC-046 | R11 - API Validation | Submit text/plain instead of JSON | API should return HTTP 415 | API returned 415 with a content-type error | PASS |
| TC-047 | R11 - API Validation | Submit malformed JSON | API should return HTTP 400 | API returned 400 with a valid-JSON-object error | PASS |
| TC-048 | R11 - API Validation | Submit a JSON array instead of an object | API should return HTTP 400 | API returned 400 with a valid-JSON-object error | PASS |
| TC-049 | R16 - Privacy | Mask student IDs in Admin report | Student IDs must display only their last four characters | Unit test confirmed 2023-59928 displays as ******9928 | PASS |
| TC-050 | R16 - RBAC | Registrar staff accesses masked report | Authorized Registrar staff should receive the report | Unit test returned HTTP 200 | PASS |
| TC-051 | R16 - RBAC | Non-Registrar staff accesses masked report | Unauthorized office staff should be denied | Unit test returned HTTP 403 | PASS |
| TC-052 | R16 - RBAC | Access masked report without login | Unauthenticated requests should be redirected to login | Unit test returned HTTP 302 | PASS |
| TC-053 | R5 - Registrar API | Simulate HTTP 400 client error | Client should raise an API error without retrying | Automated test confirmed HTTP 400 error and one request attempt | PASS |
| TC-054 | R5 - Registrar API | Simulate HTTP 500 server error | Client should retry up to three times before reporting failure | Automated test confirmed three retries and final HTTP 500 error | PASS |
| TC-055 | R5 - Registrar API | Simulate direct request timeout | Client should report a timeout error | Automated test confirmed timeout handling | PASS |
| TC-056 | R5 - Registrar API | Simulate timeout wrapped in URL error | Client should recognize and report the timeout | Automated test confirmed wrapped timeout handling | PASS |
| TC-057 | R5 - Registrar API | Return invalid JSON | Client should reject the response | Automated test confirmed invalid JSON rejection | PASS |
| TC-058 | R5 - Registrar API | Return valid JSON with an incorrect top-level structure | Client should reject the response structure | Automated test confirmed rejection of a JSON list | PASS |
| TC-059 | R10 - Registrar CSV Export | Escape formula-like text values | Formula prefixes must be neutralized before spreadsheet use | Automated test confirmed formula prefixes are escaped | PASS |
| TC-060 | R10 - Registrar CSV Export | Preserve ordinary text | Normal text should remain unchanged | Automated test confirmed ordinary text is preserved | PASS |
| TC-061 | R10 - Registrar CSV Export | Handle empty export values | None values should become empty CSV fields | Automated test confirmed None becomes an empty value | PASS |
| TC-062 | R10 - Registrar CSV Export | Export student records safely | Text fields should be protected while year level remains intact | Automated test confirmed formula protection and year-level preservation | PASS |


## 4. Automated unit test execution

**Command:**

```powershell
python -m unittest discover -s tests -v
```

**Latest verified result (November 29, 2026):**
- Tests executed: 34
- Passed: 34
- Failed: 0
- Errors: 0

### Office API tests - 16 passed

The following tests passed in `tests/test_office_api.py`:

1. Library API requires login.
2. Accounting API requires login.
3. Accounting staff cannot access Library API.
4. Library staff can access Library API.
5. Library staff cannot access Accounting API.
6. Accounting staff can access Accounting API.
7. Admin can access both office APIs.
8. Library update calls the Library service.
9. Accounting payment calls the Accounting service.
10. Student Affairs obligation creation calls its service.
11. Student Affairs obligation clearing calls its service.
12. Student Affairs clearance review calls its service.
13. Admin receives a masked clearance report.
14. Registrar staff can access the masked report.
15. Non-Registrar staff cannot access the masked report.
16. Masked report requires login.

### Privacy service tests - 4 passed

The following tests passed in `tests/test_privacy_service.py`:

1. Masks a student number correctly.
2. Masks short student numbers.
3. Handles empty student numbers.
4. Handles None values.

### Registrar API tests - 6 passed

The following tests passed in `tests/test_registrar_client.py`:

1. Handles HTTP 4xx without retrying.
2. Handles HTTP 5xx after three retries.
3. Handles direct request timeouts.
4. Handles timeouts wrapped in URL errors.
5. Rejects invalid JSON.
6. Rejects valid JSON with an invalid response structure.


Importer rejection log tests – 4 passed.
Registrar export service tests – 4 passed.

The following tests passed in `tests/test_importer_reject_logs.py`:

1. Library rejection log creates timestamped records.
2. Library rejection log appends without overwriting.
3. Accounting rejection log records source row and timestamp.
4. Accounting rejection log appends without overwriting.

### Registrar export service tests - 4 passed

The following tests passed in `tests/test_registrar_export_service.py`:

1. Protects formula-like CSV prefixes, including leading whitespace.
2. Preserves normal text.
3. Handles None values.
4. Protects CSV text fields while preserving year level.

**Result:** All 34 automated tests passed with zero failures and zero errors.

These automated results do not mean that all 58 documented test cases were individually rerun. Existing import logs, report files, manual validation evidence, and automated tests provide different forms of supporting evidence.


## 5. Compilation verification

**Command:**

```powershell
python -m compileall app importers database automation starter_kit run_imports.py
```

**Result:** Compilation completed without errors. This is supplementary verification and is not counted as a separate functional test case.

## 6. Evidence files

The following project files provide supporting evidence:

- `tests/test_office_api.py` - automated API and role-access tests
- `logs/import_log_20261127_210438.txt` - successful import pipeline log
- `logs/hold_reports/library_hold_20261127.csv` - Library HOLD report
- `logs/hold_reports/accounting_hold_20261127.csv` - Accounting HOLD report
- `logs/hold_reports/student_affairs_hold_20261127.csv` - Student Affairs HOLD report
- `rejects/library_rejects.csv` - Library rejection records and reasons
- `rejects/accounting_rejects.csv` - Accounting rejection records and reasons
- `staging/library_accepted.json` - accepted Library staging records
- `staging/accounting_accepted.json` - accepted Accounting staging records
- `tests/test_privacy_service.py` - student number masking tests    

## 7. Testing limitations and pending verification

1. The full import pipeline was not executed again during the latest validation because the source files had already been archived and imported. Existing successful import logs were used as evidence instead.
2. The rejection logs demonstrate actual rejected records, but do not prove that every validation rule was tested individually in isolation.
3. Mobile responsiveness and all client-side workflows still require additional testing.
4. HTTPS deployment and production-environment security testing remain pending.
5. R18 external evaluation by 30 raters must be conducted separately. No external evaluation results are claimed in this document.


## 8. Overall result

A total of 62 test cases (TC-001 to TC-062) are documented, covering import processing, data validation, Registrar API integration, REST API operations, role-based access control, privacy, and audit-related functionality.

The latest automated test execution completed successfully:
- Tests executed: 34
- Passed: 34
- Failed: 0
- Errors: 0

The automated tests cover office API operations, access permissions, masked clearance report access, student number masking, and Registrar API error handling.

Additional evidence is provided by existing import logs, rejection records, staging files, and daily HOLD reports.

The 58 documented cases have not all been individually rerun during the latest validation. Mobile responsiveness, production HTTPS security, and external evaluation remain pending.

R17 test documentation and automated testing evidence have been updated. Further integration and deployment testing is recommended before final project acceptance.
