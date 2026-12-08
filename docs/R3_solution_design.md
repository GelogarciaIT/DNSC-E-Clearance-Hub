# DNSC E-Clearance Hub
## R3 – System Solution Design Document

**Project:** DNSC E-Clearance Hub  
**Course:** IT312  
**Institution:** Davao del Norte State College  
**Document Type:** System Solution Design

---

## 1. Project Overview

The DNSC E-Clearance Hub is a centralized, web-based student clearance management system designed to support the clearance process of Davao del Norte State College.

The system integrates student information from the Registrar with clearance-related records from the Library, Accounting, and Student Affairs offices. It processes these records, determines individual office clearance statuses, and generates an overall clearance status for each student.

The application is developed using Python Flask, SQLite, HTML, CSS, and JavaScript. It provides role-based dashboards and REST API endpoints to support communication between the frontend and backend.

## 2. Problem Statement

Traditional clearance processes can involve separate records maintained by different institutional offices. Consolidating these records manually can require additional time and coordination, make it difficult to monitor outstanding obligations, and increase the possibility of inconsistent information.

Students may also need to coordinate with multiple offices to determine their clearance progress. Office personnel need an organized way to retrieve student records, update obligations, and monitor clearance status.

The DNSC E-Clearance Hub addresses these challenges by providing a centralized system that consolidates clearance information and automatically determines the overall clearance status of students.

## 3. Project Objectives

The project aims to:

1. Centralize student clearance information from the Registrar, Library, Accounting, and Student Affairs.
2. Automate the processing and validation of imported office records.
3. Automatically calculate individual office and overall clearance statuses.
4. Provide role-based dashboards for students, administrators, and office personnel.
5. Improve the accuracy, accessibility, and monitoring of clearance information.
6. Protect student information through authentication, authorization, input validation, and data masking.
7. Reduce repetitive manual work through automated data processing and reporting.

## 4. Scope and System Users

The system supports the following user roles:

| Stakeholder | Responsibilities |
|---|---|
| Students | View personal clearance information and monitor outstanding requirements |
| Administrators | View consolidated student records and overall clearance statuses |
| Library Personnel | Review and update Library clearance records |
| Accounting Personnel | Review balances and record payments |
| Student Affairs Personnel | Manage student obligations and review Student Affairs clearance |
| Registrar Personnel | Provide master student information and access authorized reports and exports |

The system focuses on student clearance processing and monitoring. It does not replace the internal financial, library circulation, or student information management systems of the respective offices.

## 5. Existing Process and Proposed Solution

### 5.1 Existing Process

In a process involving separate office records, clearance information must be collected and reviewed across different institutional units. Students and personnel may need to coordinate with multiple offices to determine whether requirements have been fulfilled.

### 5.2 Proposed Solution

The DNSC E-Clearance Hub provides a centralized platform where authorized personnel can access and update clearance information.

The system receives student masterlist information from the Registrar API and processes Library XML and Accounting CSV files. Validated records are stored in a centralized SQLite database.

The clearance engine evaluates the records and determines whether a student is cleared, pending, on hold, or not applicable. Authorized users can then access the relevant information through their respective dashboards.

## 6. System Architecture

### 6.1 Architecture Overview

The system follows a web-based client-server architecture.

The frontend provides browser-based interfaces for different user roles. The Flask backend handles authentication, authorization, API requests, business logic, and database operations. SQLite stores the centralized student and clearance records.

External integrations provide Registrar student information and Philippine public holiday data.

### 6.2 Architecture Diagram

```mermaid
flowchart TD
    USERS["System Users<br/>Students, Admin, Office Personnel"]

    FRONTEND["Browser-Based Interface<br/>HTML, CSS, JavaScript"]

    BACKEND["Flask Application<br/>Authentication, Authorization,<br/>Routes and Business Services"]

    API["Hub REST API<br/>JSON Communication"]

    DB[("SQLite Database<br/>Students, Office Records,<br/>Clearance and Audit Logs")]

    IMPORT["Import Automation<br/>Validation and Staging"]

    REGISTRAR["Registrar REST API"]
    LIBRARY["Library XML Export"]
    ACCOUNTING["Accounting CSV Export"]

    HOLIDAY["Nager.Date API<br/>Philippine Public Holidays"]

    ENGINE["Clearance Engine<br/>Status Calculation and Deadlines"]

    USERS --> FRONTEND
    FRONTEND <--> BACKEND
    BACKEND <--> API
    API <--> DB

    REGISTRAR --> IMPORT
    LIBRARY --> IMPORT
    ACCOUNTING --> IMPORT

    IMPORT --> DB
    DB --> ENGINE
    HOLIDAY --> ENGINE
    ENGINE --> DB
```

### 6.3 Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Backend | Python and Flask | Application logic and web services |
| Frontend | HTML, CSS, JavaScript | User interfaces and browser interactions |
| UI Framework | Bootstrap | Responsive interface components |
| Database | SQLite | Centralized application data storage |
| API Format | REST and JSON | Communication between frontend and backend |
| Data Import | Python XML and CSV processing | Processing office export files |
| Authentication | Werkzeug password hashing and Flask sessions | Secure user authentication |
| External API | Registrar REST API | Retrieval of student masterlist records |
| External API | Nager.Date | Philippine public holiday information |
| File Integrity | HMAC-SHA256 | Verification of imported source files |

## 7. System Components and Functional Modules

### 7.1 Authentication and Authorization

The system provides login and logout functionality. User access is controlled according to assigned roles and office responsibilities.

Passwords are stored using PBKDF2-SHA256 password hashing with 600,000 iterations through Werkzeug.

### 7.2 Administrator Dashboard

The administrator dashboard provides access to consolidated student records and overall clearance statuses. Administrators can search and review student clearance information.

### 7.3 Student Dashboard

Students can access their own clearance information and monitor the progress of their clearance requirements.

### 7.4 Library Module

The Library module allows authorized personnel to retrieve and update Library clearance records, including outstanding books and fines.

### 7.5 Accounting Module

The Accounting module allows authorized personnel to retrieve student balances and record payments. Payment processing includes validation of payment amounts and dates.

### 7.6 Student Affairs Module

The Student Affairs module allows authorized personnel to manage student obligations, update obligation records, and review Student Affairs clearance.

### 7.7 Import Automation

The import automation processes Registrar, Library, and Accounting data. It validates source files, executes the appropriate importers, stages accepted records, and imports the records into the database.

### 7.8 Reporting and Export

The system supports masked clearance reports and Registrar data exports in CSV, JSON, and XML formats.

## 8. Data Flow and Clearance Processing

### 8.1 Data Sources

The system receives information from three primary sources:

| Source | Data Format | Purpose |
|---|---|---|
| Registrar | REST API and JSON | Student masterlist information |
| Library | XML | Library borrower and obligation information |
| Accounting | CSV | Student balances and payment information |

Student Affairs obligations and clearance records are managed through the system's own application interface.

### 8.2 Import Processing Flow

1. The automation script checks whether the required source files and manifests exist.
2. The Library and Accounting importers verify the HMAC-SHA256 signatures of their source files.
3. The importers validate records against the Registrar masterlist and their respective mapping rules.
4. Invalid records are rejected and recorded in reject logs.
5. Accepted records are stored in JSON staging files.
6. The central import process validates the staged records.
7. Registrar, Library, and Accounting records are imported within a database transaction.
8. The clearance engine regenerates the overall clearance records.
9. The transaction is committed only when all database operations succeed.
10. Source files are moved into office-specific, timestamped archive folders after a successful database commit.

If a database operation fails, the transaction is rolled back and the source files are retained for investigation.

### 8.3 Clearance Status Calculation

The clearance engine evaluates the student's status across the Library, Accounting, and Student Affairs offices.

| Condition | Office Status |
|---|---|
| Library record is missing | PENDING |
| Library record indicates an outstanding requirement | HOLD |
| Accounting record is missing | PENDING |
| Accounting balance is greater than zero | HOLD |
| Accounting balance is zero or less | CLEARED |
| Student Affairs has outstanding obligations | HOLD |
| Student Affairs clearance record is missing | PENDING |

The system determines the overall clearance status using the following priority:

1. If the student is on Leave of Absence (LOA), the overall status is NOT_APPLICABLE.
2. If at least one office has a HOLD status, the overall status is HOLD.
3. If there is no HOLD but at least one office is PENDING, the overall status is PENDING.
4. If all applicable office requirements are cleared, the overall status is CLEARED.

### 8.4 Clearance Deadline

The system uses a standard clearance period of ten working days.

The deadline calculation excludes weekends and Philippine public holidays retrieved through the Nager.Date API. Existing clearance deadlines are preserved during clearance record regeneration. Students with LOA status do not receive a clearance deadline.

## 9. Security and Data Protection

The system incorporates security measures to protect student information and prevent unauthorized access.

### 9.1 Authentication

Passwords are hashed using PBKDF2-SHA256 through Werkzeug. The system verifies passwords using secure password hash verification functions.

### 9.2 Role-Based Access Control

Access to application routes and API endpoints is restricted according to user roles and office assignments.

Students are restricted to their own clearance information, while office personnel are authorized to access the records required for their responsibilities.

### 9.3 Input Validation

The system validates API request bodies, query parameters, imported files, and office records using defined field allow-lists and validation rules.

### 9.4 Database Security

Database operations use parameterized SQL queries to reduce the risk of SQL injection.

### 9.5 Imported File Integrity

The system verifies HMAC-SHA256 signed manifests before processing imported files. Manifest verification includes file integrity checks and replay protection through nonce tracking.

### 9.6 Data Privacy

The system provides masked student identifiers in public or posted clearance reports to reduce unnecessary exposure of personal information.

Audit records are maintained for relevant office clearance actions.

### 9.7 Application Configuration

Sensitive application configuration is loaded through environment variables and the `.env` configuration file rather than being embedded directly in application source code.

Production deployment must use HTTPS and secure session-cookie settings.

## 10. Proposed Emerging Technology Components

The following technologies are proposed enhancements to the existing system. They are not represented as completed or currently implemented features.

### 10.1 QR-Based Digital Clearance Slip

**Description**

A QR-based digital clearance slip is proposed to provide a convenient way to verify a student's clearance status.

After a student completes the applicable clearance requirements, the system could generate a digital clearance slip containing a QR code linked to a signed verification token.

Authorized office personnel could scan the QR code and verify the token through a dedicated Hub API endpoint.

**Proposed Features**

- Generate a QR code for an eligible student's clearance record.
- Use a cryptographically signed token to prevent unauthorized modification.
- Verify the token through an authorized API endpoint.
- Display only the necessary clearance verification information.
- Support token expiration or revocation.

**Justification**

QR-based verification can reduce manual checking, improve the speed of clearance confirmation, and provide a more convenient method for authorized personnel to validate clearance records.

**Security Considerations**

The QR code should not contain sensitive student information in plain text. Verification must occur through the backend, and the token must be protected against tampering, unauthorized reuse, and misuse.

### 10.2 Progressive Web Application (PWA)

**Description**

A Progressive Web Application is proposed to improve the accessibility of the existing browser-based system.

The PWA enhancement would allow users to install the application on compatible devices and provide selected offline capabilities.

**Proposed Features**

- Installable application through a web app manifest.
- Service worker for controlled caching of static application resources.
- Responsive interface for desktop and mobile devices.
- Offline access to non-sensitive static resources.
- Clear indication when the application is offline or reconnecting.

**Justification**

A PWA can improve accessibility and convenience for students and office personnel, particularly when using mobile devices or experiencing intermittent internet connectivity.

**Security Considerations**

Sensitive student records, authentication credentials, and clearance updates should not be cached indiscriminately. Any offline capability must respect role-based access controls and synchronize authorized changes securely when connectivity is restored.

## 11. Digital Transformation Impact

The DNSC E-Clearance Hub supports digital transformation by improving the way clearance information is processed, accessed, and managed.

### 11.1 Centralized Information Management

The system consolidates clearance information from multiple offices into a centralized database, reducing the need to manually combine separate records.

### 11.2 Improved Operational Efficiency

Automated imports and clearance calculations reduce repetitive manual processing and help personnel monitor student requirements more efficiently.

### 11.3 Improved Information Accuracy

Validation rules, signed file manifests, and automated status calculations help reduce errors and improve consistency across clearance records.

### 11.4 Improved Accessibility

Role-based dashboards provide students and authorized personnel with access to relevant clearance information through a web browser.

### 11.5 Better Monitoring and Accountability

Clearance records, audit logs, and reports support monitoring of outstanding requirements and relevant office actions.

### 11.6 Future Digital Improvements

The proposed QR-based clearance slip and PWA can further improve verification, accessibility, and convenience when implemented and properly tested.

## 12. Limitations and Future Improvements

The current system uses SQLite and is intended for the project's current scope and deployment environment. A larger institutional deployment may require a more scalable database and production infrastructure.

Other future improvements include:

1. Implementing and testing QR-based digital clearance verification.
2. Developing PWA installation and offline capabilities.
3. Deploying the application through HTTPS with production-ready server configuration.
4. Integrating with an official institutional Registrar API.
5. Improving monitoring, backup, and recovery procedures.
6. Conducting broader user evaluation and usability testing.

The proposed enhancements must undergo security testing and user acceptance testing before being considered operational features.

## 13. Supporting Technical Documentation

The following project documents provide additional technical details:

| Document | Description |
|---|---|
| `api_specification.md` | REST API endpoints, request formats, authentication, and response specifications |
| `library_mapping.md` | Library source field mapping and validation rules |
| `accounting_mapping.md` | Accounting source field mapping and validation rules |
| `R17_test_cases.md` | System testing documentation and test evidence |
| `R18_rater_masterlist.md` | User evaluation preparation and participant masterlist |

## 14. Conclusion

The DNSC E-Clearance Hub provides a centralized web-based solution for managing and monitoring student clearance requirements. Through data integration, automated processing, role-based access, and centralized clearance computation, the system aims to improve the efficiency, consistency, and accessibility of the institutional clearance process.

The proposed QR-based digital clearance slip and Progressive Web Application provide opportunities for future improvements in clearance verification and system accessibility. These enhancements can extend the capabilities of the existing platform after implementation, security validation, and testing.