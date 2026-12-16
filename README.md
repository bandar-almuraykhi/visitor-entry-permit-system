# Visitor Entry Permit System

## Overview

A full-stack web application for managing building entry permits
using Flask, MySQL, HTML, CSS, and JavaScript.

The system allows visitors to request permits, administrators to
review requests, and security guards to verify permits and
register visitor entry and exit.

## Features

### Visitor
- Register and log in.
- Create, view, search, and filter personal permits.
- Edit and cancel pending permits.
- View rejection reasons for rejected permits.
- View approved and used permits and download QR codes.

### Administrator
- View, search, and filter all permits.
- Approve or reject permit requests.
- View approved and used permit details and QR codes.
- View statistics and visitor activity reports.
- Export and download CSV reports.

### Security Guard
- Verify permits manually or by scanning QR code images.
- Identify whether entry or exit is allowed.
- Register visitor entry and exit.
- Prevent invalid and duplicate entry or exit operations.

### General
- Session-based authentication and role-based authorization.
- Password hashing and input validation.
- Unique permit codes and overlapping permit prevention.
- Automatic expiration of pending and approved permits.
- Responsive frontend and REST API integration.

## Technologies

- Python 3 and Flask
- MySQL and MySQL Connector/Python
- HTML5, CSS3, JavaScript, and Jinja2
- Werkzeug and python-dotenv
- qrcode, Pillow, and html5-qrcode
- Postman
- Git and GitHub

## Project Structure

```text
visitor-entry-permit-system/
├── app.py
├── config.py
├── db.py
├── utils.py
├── create_user.py
├── schema.sql
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── routes/
├── templates/
├── static/
│   ├── css/
│   └── js/
└── exports/
```

The `exports/` directory is created automatically when
a CSV report is generated.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/bandar-almuraykhi/visitor-entry-permit-system.git
cd visitor-entry-permit-system
```

### 2. Create and Activate a Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Update the configuration with your local credentials:

| Variable | Example |
|---|---|
| SECRET_KEY | your-secret-key |
| DB_HOST | localhost |
| DB_PORT | 3306 |
| DB_USER | root |
| DB_PASSWORD | your-password |
| DB_NAME | visitor_permit_db |
| SESSION_COOKIE_SECURE | false |

The `.env` file is excluded from Git tracking.
Enable secure cookies when deploying over HTTPS.

### 5. Set Up the Database

Open `schema.sql` in MySQL Workbench and execute
the entire script.

**Warning:** Running the script again drops and recreates
the application tables, removing existing application data.

### 6. Create User Accounts

Visitors can register through the registration page.

To create administrator and security guard accounts, run:

```bash
python create_user.py
```

Follow the prompts to create each account.

### 7. Run the Application

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

Press `Ctrl + C` to stop the application.

## Test Accounts

The following credentials were used during local testing.

| Role | Email | Password |
|---|---|---|
| Visitor | bandar@example.com | Visitor123 |
| Administrator | admin@example.com | Admin123 |
| Security Guard | guard@example.com | Guard123 |

These are demonstration credentials only.
The accounts must be created after setting up a new database.

## Database Design

The database contains five related tables:

| Table | Purpose |
|---|---|
| roles | User roles |
| users | User accounts and hashed passwords |
| permits | Visitor permit requests |
| permit_reviews | Approval and rejection records |
| entry_logs | Visitor entry and exit records |

The schema includes primary keys, foreign keys, UNIQUE,
NOT NULL, CHECK constraints, and indexes.

The application uses parameterized queries, transactions,
JOIN operations, and GROUP BY queries.

## Permit Lifecycle

```text
PENDING ──> APPROVED ──> USED
    │           │
    │           └─────> EXPIRED
    │
    ├─────> REJECTED
    │
    └─────> EXPIRED
```

### Business Rules

- Only pending permits can be edited or cancelled.
- Permit requests can start in the current minute or later.
- The end date must be after the start date and in the future.
- Overlapping pending or approved permits are prevented.
- Approved permits receive a unique 12-character code.
- Rejection requires a reason that is visible to the visitor.
- Only pending and approved permits become expired when validity ends.
- Used and rejected permits retain their statuses.
- Only approved permits within their validity period allow entry.
- The first registered entry changes the status to USED.
- Used permits with an open entry log allow exit, even after the validity period ends.
- Each permit supports one entry and one exit.
- Exit requires a previously registered entry.
- Completed visits cannot be verified for another entry or exit.

## REST API Endpoints

The application provides 22 REST API endpoints.

### Authentication

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auth/register` | Public |
| POST | `/api/auth/login` | Public |
| POST | `/api/auth/logout` | Authenticated |
| GET | `/api/auth/me` | Authenticated |

### Visitor Permits

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/permits` | Visitor |
| POST | `/api/permits` | Visitor |
| GET | `/api/permits/<id>` | Owner or Admin |
| PUT | `/api/permits/<id>` | Visitor |
| DELETE | `/api/permits/<id>` | Visitor |

### Administration

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/admin/permits` | Admin |
| POST | `/api/admin/permits/<id>/approve` | Admin |
| POST | `/api/admin/permits/<id>/reject` | Admin |

### Entrance Management

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/entrance/verify` | Security Guard |
| POST | `/api/entrance/entry` | Security Guard |
| POST | `/api/entrance/exit` | Security Guard |

### Reports

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/reports/status` | Admin |
| GET | `/api/reports/daily` | Admin |
| GET | `/api/reports/company` | Admin |

### QR Code

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/permits/<id>/qr` | Owner or Admin |

### CSV Export

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/reports/export` | Admin |
| GET | `/api/reports/exports` | Admin |
| GET | `/api/reports/exports/<filename>` | Admin |

## API Response Format

Successful response:

```json
{
    "success": true,
    "data": {}
}
```

Error response:

```json
{
    "success": false,
    "error": {
        "message": "Error description"
    }
}
```

Successful QR code and CSV download requests return files
instead of JSON.

### HTTP Status Codes

| Code | Description |
|---|---|
| 200 | OK |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 405 | Method Not Allowed |
| 409 | Conflict |
| 500 | Internal Server Error |

## QR Code Integration

QR codes are available for approved and used permits and
contain only the unique permit code.

Visitors can display and download QR codes for their own
approved and used permits.

Administrators can also view permit details and download
QR codes for approved and used permits.

Security guards can upload QR code images to automatically
extract and verify permit codes.

The verification process determines whether entry or exit
is allowed based on the permit status, validity period,
and entry log.

Manual code entry is available as an alternative.

## CSV Report Export

Administrators can export the following reports:

- Permits by Status
- Visitors per Day
- Visitors per Company

CSV files are stored in the `exports/` directory with unique
timestamped filenames.

Only administrators can export, list, and download reports.
Filename validation is applied to prevent unauthorized file access.

## Testing

The application was tested using Postman, MySQL Workbench,
and browser-based testing.

The main tests included:

- Registration, login, logout, and role-based access.
- Permit creation, editing, cancellation, and filtering.
- Invalid dates and overlapping permit requests.
- Permit approval and rejection.
- Complete visitor entry and exit workflow.
- Duplicate entry and exit prevention.
- Permit expiration and validity restrictions.
- QR code generation, scanning, and access restrictions.
- CSV export, download, and access restrictions.
- Frontend validation and network error handling.
- Responsive layout.

### Supervisor Review and Regression Testing

Additional tests were performed after addressing supervisor
feedback:

- Missing and non-string registration passwords.
- Preservation of used and rejected permit statuses.
- Expiration of pending and approved permits.
- Rejection reason retrieval and display.
- Permit page and QR code access after entry.
- Entry and exit verification based on visitor activity.
- Exit after the permit validity period ends.
- Administrator access to permit details and QR codes.
- Unauthorized permit access prevention.
- Current-minute permit creation.
- Past date and overlapping permit rejection.
- Immediate permit approval and entry verification.

## Git Workflow

The project follows a feature-based Git workflow:

- `main`: Stable project version.
- `develop`: Integration branch.
- `feature/*`: Individual feature branches.

GitHub Issues and Pull Requests are used to manage
development tasks and merge completed features.

## Known Limitations

- Expiration of pending and approved permits is updated
  when relevant application requests are processed.
- QR code scanning uses an external JavaScript library
  loaded through a CDN.
- The application is configured for local development.
  Production deployment requires additional security
  and server configuration.

## Screenshots

### 1. Login Page

![Login Page](screenshots/01-login-page.png)

### 2. Registration Page

![Registration Page](screenshots/02-registration-page.png)

### 3. Visitor Dashboard

![Visitor Dashboard](screenshots/03-visitor-dashboard.png)

### 4. Approved Permit and QR Code

![Approved Permit](screenshots/04-approved-permit.png)

### 5. Admin Dashboard and Statistics

![Admin Dashboard](screenshots/05-admin-dashboard.png)

### 6. Valid Permit Verification

![Valid Permit](screenshots/06-valid-permit.png)

### 7. Invalid Permit Verification

![Invalid Permit](screenshots/07-invalid-permit.png)

### 8. Visitor Entry Registration

![Visitor Entry](screenshots/08-visitor-entry.png)

### 9. Visitor Exit Registration

![Visitor Exit](screenshots/09-visitor-exit.png)

### 10. Reports and CSV Export

![CSV Export](screenshots/10-csv-export.png)

## Author

Bandar Mislat Almuraykhi

Software Engineering Student

Tuwaiq Academy - Cooperative Training Project