# DNSC E-Clearance Hub – REST API Specification

**API Base URL:** `/api`  
**Framework:** Flask  
**Data Format:** JSON  
**Authentication:** Session-based authentication  
**Academic Term:** Active clearance term configured by the application

## 1. Overview

The DNSC E-Clearance Hub exposes REST API endpoints for retrieving and updating student clearance information across the Registrar, Library, Accounting, and Student Affairs offices.

The API uses HTTP methods to identify the requested operation and JSON responses to communicate results.

The API contains 14 endpoints, satisfying the Group requirement of at least 8 REST API endpoints.

## 2. Authentication and Authorization

The API uses the authenticated Flask session.

| User role | Access |
|---|---|
| ADMIN | Administrative and office API endpoints |
| STAFF – LIBRARY | Library endpoints |
| STAFF – ACCOUNTING | Accounting endpoints |
| STAFF – STUDENT_AFFAIRS | Student Affairs endpoints |
| STAFF – REGISTRAR | Access to Registrar-authorized student and clearance functions, including QR verification |
| Unauthenticated user | Protected endpoints denied |

Authentication responses:

| Condition | HTTP status |
|---|---:|
| No authenticated session | 401 Unauthorized |
| Authenticated but unauthorized role or office | 403 Forbidden |

The CSRF token endpoint is available to support session-based requests.

## 3. Endpoint Inventory

All paths below are relative to `/api`.

| No. | Method | Endpoint | Authorized Role | Purpose |
|---|---|---|---|---|
| 1 | GET | `/csrf-token` | Session-based CSRF support | Retrieve a CSRF token |
| 2 | GET | `/clearance` | ADMIN | Retrieve clearance records |
| 3 | POST | `/clearance/<student_no>/qr` | ADMIN; STUDENT (own record only) | Issue a student clearance QR code |
| 4 | GET | `/students` | ADMIN | Retrieve student records |
| 5 | GET | `/student-affairs/records` | ADMIN; Student Affairs staff | Retrieve Student Affairs records |
| 6 | GET | `/student-affairs/obligations` | ADMIN; Student Affairs staff | Retrieve student obligations |
| 7 | POST | `/student-affairs/obligations` | ADMIN; Student Affairs staff | Create a student obligation |
| 8 | PATCH | `/student-affairs/obligations/<record_id>` | ADMIN; Student Affairs staff | Clear a student obligation |
| 9 | POST | `/student-affairs/review/<student_no>` | ADMIN; Student Affairs staff | Review Student Affairs clearance |
| 10 | GET | `/library/records` | ADMIN; Library staff | Retrieve Library records |
| 11 | PATCH | `/library/records/<record_id>` | ADMIN; Library staff | Update a Library record |
| 12 | GET | `/accounting/records` | ADMIN; Accounting staff | Retrieve Accounting records |
| 13 | POST | `/accounting/payments/<record_id>` | ADMIN; Accounting staff | Record an Accounting payment |
| 14 | POST | `/clearance/qr/verify` | ADMIN; authorized office staff | Verify a student clearance QR token |

## 4. Request Specifications

### 4.1 Retrieve CSRF Token

**GET** `/api/csrf-token`

Request body: None.

Successful response – HTTP 200:

```json
{
  "csrf_token": "generated-csrf-token"
}
```

### 4.2 Retrieve All Clearance Records

**GET** `/api/clearance`

Authorization: ADMIN.

Request body: None.

Successful response – HTTP 200.

Returns the active term, record count, and clearance records containing:

- `id`
- `student_no`
- `term`
- `library_status`
- `accounting_status`
- `student_affairs_status`
- `overall_status`
- `clearance_deadline`
- `updated_at`

### 4.3 Retrieve Students

**GET** `/api/students`

Authorization: ADMIN.

Request body: None.

Successful response – HTTP 200.

Returns the student count and student records containing:

- `student_no`
- `first_name`
- `last_name`
- `program`
- `year_level`
- `status`

### 4.4 Retrieve Student Affairs Records

**GET** `/api/student-affairs/records`

Authorization: ADMIN or Student Affairs staff.

Request body: None.

Successful response – HTTP 200.

Returns the active term, record count, and student records containing:

- `student_no`
- `first_name`
- `last_name`
- `program`
- `year_level`
- `status`
- `outstanding_count`

### 4.5 Retrieve Student Affairs Obligations

**GET** `/api/student-affairs/obligations`

Authorization: ADMIN or Student Affairs staff.

Request body: None.

Successful response – HTTP 200.

Returns the active term, record count, and obligation records containing:

- `id`
- `student_no`
- `first_name`
- `last_name`
- `obligation_type`
- `description`
- `status`

### 4.6 Create Student Affairs Obligation

**POST** `/api/student-affairs/obligations`

Authorization: ADMIN or Student Affairs staff.

Content-Type: `application/json`

Required JSON fields:

| Field | Type | Validation |
|---|---|---|
| `student_no` | String | Must pass student number validation |
| `obligation_type` | String | ORGANIZATION or EQUIPMENT |
| `description` | String | 1–500 characters after trimming |

Example request:

```json
{
  "student_no": "2026-00001",
  "obligation_type": "ORGANIZATION",
  "description": "Outstanding organization requirement"
}
```

Successful response – HTTP 201:

```json
{
  "message": "Student Affairs obligation created successfully."
}
```

### 4.7 Clear Student Affairs Obligation

**PATCH** `/api/student-affairs/obligations/{record_id}`

Authorization: ADMIN or Student Affairs staff.

Content-Type: `application/json`

Required JSON field:

| Field | Type | Accepted value |
|---|---|---|
| `status` | String | CLEARED |

Example request:

```json
{
  "status": "CLEARED"
}
```

Successful response – HTTP 200.

Returns a message, record ID, and updated status.

### 4.8 Review Student Affairs Clearance

**POST** `/api/student-affairs/review/{student_no}`

Authorization: ADMIN or Student Affairs staff.

Content-Type: `application/json`

Required JSON field:

| Field | Type | Validation |
|---|---|---|
| `term` | String | Must match the active academic term |

Example request:

```json
{
  "term": "ACTIVE_CLEARANCE_TERM"
}
```

Successful response – HTTP 200.

Returns a message, student number, term, and clearance status.

### 4.9 Retrieve Library Records

**GET** `/api/library/records`

Authorization: ADMIN or Library staff.

Request body: None.

Successful response – HTTP 200.

Returns the active term, record count, and Library records containing:

- `id`
- `student_no`
- `first_name`
- `last_name`
- `program`
- `year_level`
- `student_status`
- `unreturned_books`
- `unpaid_fines`
- `clearance_status`

### 4.10 Update Library Record

**PATCH** `/api/library/records/{record_id}`

Authorization: ADMIN or Library staff.

Content-Type: `application/json`

Required JSON fields:

| Field | Type | Validation |
|---|---|---|
| `unreturned_books` | Integer | Non-negative integer |
| `unpaid_fines` | Number | Numeric value |

Example request:

```json
{
  "unreturned_books": 0,
  "unpaid_fines": 0
}
```

Successful response – HTTP 200.

Returns a message, record ID, and updated clearance status.

### 4.11 Retrieve Accounting Records

**GET** `/api/accounting/records`

Authorization: ADMIN or Accounting staff.

Request body: None.

Successful response – HTTP 200.

Returns the active term, record count, and Accounting records containing:

- `id`
- `student_no`
- `first_name`
- `last_name`
- `program`
- `year_level`
- `student_status`
- `assessed`
- `paid`
- `balance`
- `last_payment_date`
- `clearance_status`

### 4.12 Record Accounting Payment

**POST** `/api/accounting/payments/{record_id}`

Authorization: ADMIN or Accounting staff.

Content-Type: `application/json`

Required JSON fields:

| Field | Type | Validation |
|---|---|---|
| `amount` | Number | Must be numeric; Boolean values are rejected |
| `payment_date` | String | Must be text |

Example request:

```json
{
  "amount": 500,
  "payment_date": "2026-11-29"
}
```

Successful response – HTTP 200.

Returns a message, record ID, and new balance.

### 4.13 Issue Student Clearance QR

**Endpoint:** `POST /api/clearance/<student_no>/qr`

**Authorization:** ADMIN or authenticated STUDENT (own student record only).

**Description:** Issues a QR code for the student's clearance record for the active academic term.

**Request Body:** None required.

**Path Parameter:**
- `student_no` – Student number in `YYYY-NNNNN` format.

**Successful Response (201 Created):**
- `message` – Confirmation message.
- `qr_image` – Generated QR image.
- `issued_at` – QR issuance timestamp.
- `expires_at` – QR expiration timestamp.

**Possible Error Responses:**
- `400 Bad Request` – Invalid student number.
- `401 Unauthorized` – User is not authenticated.
- `403 Forbidden` – User is not authorized to issue the QR code.
- `404 Not Found` – No clearance record exists for the active term.
- `409 Conflict` – QR token issuance error.
- `500 Internal Server Error` – Unexpected server error.

### 4.14 Verify Student Clearance QR

**Endpoint:** `POST /api/clearance/qr/verify`

**Authorization:** ADMIN or STAFF assigned to LIBRARY, ACCOUNTING, REGISTRAR, or STUDENT_AFFAIRS.

**Description:** Validates a submitted student clearance QR token.

**Request Body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `token` | String | Yes | QR verification token (maximum 4096 characters). |

**Success Response – HTTP 200 OK**

Returns the current student clearance verification result.

Example JSON response:

{
  "valid": true,
  "student_name": "Juan Dela Cruz",
  "student_no": "****-*****",
  "term": "1S 2026-2027",
  "library_status": "CLEARED",
  "accounting_status": "CLEARED",
  "student_affairs_status": "CLEARED",
  "overall_status": "CLEARED",
  "expires_at": "2026-12-15T10:00:00+00:00"
}

## 5. Common Validation Rules

The API applies shared validation to JSON write requests.

| Validation condition | HTTP status |
|---|---:|
| Content-Type is not application/json | 415 Unsupported Media Type |
| Invalid JSON or body is not a JSON object | 400 Bad Request |
| Unsupported JSON fields | 400 Bad Request |
| Missing required JSON fields | 400 Bad Request |
| Unsupported query parameters | 400 Bad Request |

Additional endpoint-specific validation is applied to student numbers, obligation types, descriptions, payment amounts, book counts, fines, and academic terms.

## 6. Common Error Responses

Errors are returned as JSON objects.

Example:

```json
{
  "error": "Invalid request."
}
```

The following status codes are used by the inspected endpoints:

| HTTP status | Meaning |
|---:|---|
| 200 | Request completed successfully |
| 201 | Resource created successfully |
| 400 | Invalid request or input |
| 401 | Authentication required |
| 403 | Access denied |
| 404 | Requested record or student not found |
| 409 | Conflict with an existing record or business rule |
| 415 | Unsupported media type |
| 500 | Internal server error |

Not every endpoint uses every status code. Applicable responses depend on its validation and business rules.

## 7. Security and Data Handling

The inspected API implementation includes:

1. Session-based authentication.
2. Role-based and office-based authorization.
3. JSON field allow-lists for write operations.
4. Rejection of unsupported query parameters.
5. Input type and value validation.
6. Parameterized SQL queries in the inspected data-access code.
7. CSRF token retrieval for session-based requests.
8. Server-side error handling that avoids returning internal exception details to API clients.

## 8. Frontend Integration

The web dashboards communicate with the Flask API using JavaScript `fetch()` requests.

Verified frontend integrations include:

- Admin dashboard: student and clearance retrieval.
- Library dashboard: record retrieval and updates.
- Accounting dashboard: record retrieval and payment submission.
- Student Affairs dashboard: record retrieval, obligation creation, updates, and clearance reviews.
- Student interface: retrieves the authenticated student's clearance through a JSON endpoint.

The browser-facing dashboards use API requests rather than directly querying the SQLite database.

## 9. Implementation Reference

Primary implementation file:

`app/api_routes.py`

Additional student clearance endpoint:

`app/routes.py`

Frontend JavaScript files:

- `app/static/js/admin_dashboard.js`
- `app/static/js/library_dashboard.js`
- `app/static/js/accounting_dashboard.js`
- `app/static/js/student_affairs.js`
- `app/static/js/student_details.js`

**Documentation note:** This specification was prepared by inspecting the application's route definitions, authorization decorators, request validation helpers, and response-building code. Examples use illustrative student and record values; they are not actual student records.
