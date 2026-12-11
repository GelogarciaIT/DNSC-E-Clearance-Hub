# DNSC E-Clearance Hub

## 1. Project Overview

The DNSC E-Clearance Hub is a web-based student clearance management system developed using Python, Flask, and SQLite. It helps students and authorized school personnel manage and monitor clearance requirements through a centralized platform.

### Main Features
- Student clearance status monitoring
- Library and Accounting clearance management
- Student Affairs obligation management
- Registrar student record management
- QR-based digital clearance slips and verification
- Role-based access control for students, staff, and administrators
- Account management and audit logging

## 2. Technologies and Requirements

- Python 3.15 or a compatible supported Python version
- Flask
- SQLite
- Visual Studio Code
- A modern web browser

## 3. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/GelogarciaIT/DNSC-E-Clearance-Hub.git
cd DNSC-E-Clearance-Hub
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a local `.env` file in the project root using `.env.example` as a reference.

The application uses these environment variables:

- `FLASK_SECRET_KEY`
- `QR_TOKEN_SECRET`
- `STARTER_HMAC_KEY`
- `REGISTRAR_API_KEY`
- `PUBLIC_BASE_URL`

Replace the placeholder values with locally generated secrets. Do not commit the actual `.env` file to the repository.

For local browser access, configure `PUBLIC_BASE_URL` to use the local application address.

### Step 5: Initialize the Database

Run the database setup scripts in this order:

```bash
python database/schema.py
python database/add_clearance_deadline.py
python -m database.student_affairs_schema
python -m database.auth_schema
python -m database.account_management_schema
python -m database.add_audit_log
python -m database.qr_schema
```

### Step 6: Create an Administrator Account

```bash
python create_admin.py
```

Follow the prompts to create the administrator username and password.

## 4. Running the Importer

Prepare the required authorized source files for the Registrar, Library, and Accounting imports according to the project's importer requirements.

Run the importer from the project root:

```bash
python run_imports.py
```

Review the import summary and any rejected records or validation errors after execution.

Use only authorized and properly prepared source data. Keep sensitive student information and import files out of public Git commits.

## 5. Running the Server

Activate the virtual environment if it is not already active, then run:

```bash
python -m flask --app app run --host=127.0.0.1 --port=5000
```

Open the application in a browser:

```text
http://127.0.0.1:5000
```

Keep the terminal running while using the application.

## 6. Accessing the Client Application

The client application is accessed through a web browser. No separate frontend server is required for the Flask application.

Users can log in using their assigned accounts and access the features permitted by their roles:

- **Administrator:** manages system accounts and has administrative access.
- **Staff:** accesses the functions assigned to their office.
- **Student:** views personal clearance information and available student services.

For access from another device on the same Wi-Fi network, configure `PUBLIC_BASE_URL` with the host computer's LAN IP address and run:

```bash
python -m flask --app app run --host=0.0.0.0 --port=5000
```

Then access the application using:

```text
http://YOUR-LAN-IP:5000
```

The phone and host computer must be connected to the same network. Configure firewall access when necessary.

## 7. Security Notes

- Never commit `.env` or real secret keys.
- Use `.env.example` only as a placeholder configuration template.
- Do not upload real student records, passwords, or sensitive import files to a public repository.
- Use authorized accounts and observe role-based access restrictions.
- Generate separate local secrets for each development environment.
- Do not share administrator credentials.

## 8. Repository

GitHub Repository: https://github.com/GelogarciaIT/DNSC-E-Clearance-Hub.git