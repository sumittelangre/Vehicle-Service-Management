# Vehicle Service Management System

A web application for a small vehicle service center. It manages customers, vehicles, service bookings, service status, parts used, labour charges, bills, payments and service history in one place.

Built as a B.Tech Computer Science mini project with Python (Flask), MySQL, HTML, CSS, Bootstrap and JavaScript.

## Features

- **Login and roles:** secure login with hashed passwords and two roles, Admin and Service Staff
- **Customers:** add, edit, delete, search, view with vehicles and service history
- **Vehicles:** add, edit, delete, search by registration number or owner, service history per vehicle
- **Service booking:** booking form, filters by status, date and registration number
- **Service status:** controlled flow with rules, staff assignment and service notes
- **Service cost:** parts and labour entry with automatic subtotal, GST and total
- **Parts inventory:** add, edit, delete, search, automatic stock reduction, low-stock highlight
- **Billing:** invoice with a unique number, printable layout and Print button
- **Payments:** Cash, UPI, Card or Other, with the invoice marked Paid
- **Dashboard:** live counts, recent bookings, recent payments, total revenue and monthly revenue

## Technology stack

| Layer | Technology |
|---|---|
| Language | Python 3 |
| Web framework | Flask with blueprints |
| Templates | Jinja2 |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript |
| Database | MySQL (XAMPP) |
| ORM and driver | Flask-SQLAlchemy, PyMySQL |
| Authentication | Flask-Login, Werkzeug password hashing |
| Form protection | Flask-WTF (CSRF) |
| Configuration | python-dotenv (`.env` file) |

## System requirements

- Windows 10 or 11
- Python 3.10 or newer (tick "Add Python to PATH" when installing)
- XAMPP (for MySQL)
- A web browser with internet access (Bootstrap is loaded from a CDN)
- Visual Studio Code (recommended)

## Installation

1. Clone or download this repository and open the folder in VS Code.
2. Open the terminal in VS Code and create a virtual environment:

   ```
   python -m venv venv
   venv\Scripts\activate
   ```

3. Install the libraries:

   ```
   pip install -r requirements.txt
   ```

## MySQL database setup

1. Open the XAMPP Control Panel and start **MySQL**.
2. Create an empty database named `vehicle_service`. You can use phpMyAdmin (click **New**, type the name, click **Create**) or this command:

   ```
   C:\xampp\mysql\bin\mysql.exe -u root -e "CREATE DATABASE vehicle_service CHARACTER SET utf8mb4;"
   ```

3. Create the tables and the default admin account (after setting up `.env` below):

   ```
   python database/init_db.py
   ```

The table definitions are also available in `schema.sql`.

## Environment variables

Copy the example file and edit it:

```
copy .env.example .env
```

| Variable | Meaning |
|---|---|
| `SECRET_KEY` | Long random string used to sign sessions and CSRF tokens |
| `DB_HOST`, `DB_PORT` | MySQL server (default `localhost` and `3306`) |
| `DB_USER`, `DB_PASSWORD` | MySQL login (XAMPP default: user `root`, empty password) |
| `DB_NAME` | Database name (`vehicle_service`) |
| `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Default admin account created by `init_db.py` |
| `SERVICE_CENTER_NAME` | Name shown in the menu, login page and invoice |
| `GST_RATE` | GST percentage added to the bill (default 18) |
| `FLASK_DEBUG` | Use `1` only while developing |

Generate a secret key with:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

The `.env` file is never uploaded to GitHub. Do not share it.

## How to run

1. Start MySQL in the XAMPP Control Panel.
2. Activate the virtual environment and start the app:

   ```
   venv\Scripts\activate
   python run.py
   ```

3. Open **http://127.0.0.1:5000** in your browser.
4. Press `Ctrl + C` in the terminal to stop the app.

## Default login

| Role | Email | Password |
|---|---|---|
| Admin | `admin@servicecenter.local` | `Admin@123` |

These come from `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`. Change them for real use.

### Adding a Service Staff account

There is no user management page yet. Create a staff user with this command (change the name, email and password):

```
python -c "from app import create_app, db; from app.models import User; app = create_app(); app.app_context().push(); u = User(name='Ravi Staff', email='staff@servicecenter.local', role='staff'); u.set_password('Staff@123'); db.session.add(u); db.session.commit(); print('Staff created')"
```

## Roles

| Feature | Admin | Service Staff |
|---|---|---|
| Dashboard | Full, with revenue | Service counts and own active jobs |
| Customers | Add, edit, delete, view | View only |
| Vehicles | Add, edit, delete, view | Add, edit, view |
| Bookings | Create, assign staff, update | View, update status, notes, parts, labour |
| Parts inventory | Manage | No access |
| Invoices and payments | Generate, record payment, view | No access |

## Workflow

```
Customer -> Vehicle -> Service Booking -> Service Job -> Parts and Labour -> Invoice -> Payment -> Service History
```

Booking status flow:

```
Booked -> Confirmed -> In Service -> Completed -> Delivered
   |          |
   +----------+--> Cancelled
```

Rules:

- A staff member must be assigned before the service starts.
- Parts and labour can be added only while the service is **In Service**.
- At least one part or labour charge is needed before the service is completed.
- An invoice can be generated only for a **Completed** service, once per service.
- A vehicle can be marked **Delivered** only after its invoice is fully paid.

## Service cost calculation

```
Parts total  = sum of (quantity x unit price)
Labour total = sum of (hours x hourly rate)
Subtotal     = Parts total + Labour total
GST          = Subtotal x GST rate / 100
Grand total  = Subtotal + GST
```

Example: Brake Pad Set Rs. 2,400 + 2 hours labour at Rs. 500 = Rs. 3,400. GST at 18% = Rs. 612. Total = **Rs. 4,012**.

## Project structure

```
vehicle_service_management/
|-- app/
|   |-- __init__.py          application factory, extensions, error pages
|   |-- models.py            database models (10 tables)
|   |-- routes/              auth, customers, vehicles, bookings,
|   |                        parts, invoices, dashboard
|   |-- utils/               validators, status rules, billing,
|   |                        stats, decorators, formatting
|   |-- templates/           base layout, macros and one folder per module
|   `-- static/              css/style.css, js/app.js
|-- database/
|   `-- init_db.py           creates tables and the default admin
|-- config.py                settings read from .env
|-- run.py                   starts the application
|-- schema.sql               MySQL table definitions
|-- requirements.txt         Python libraries
`-- .env.example             template for the settings
```

## Database

The database has 10 related tables:

| Table | Purpose |
|---|---|
| `users` | Admin and staff accounts (passwords stored as hashes) |
| `customers` | Customers (phone number is unique) |
| `vehicles` | Vehicles owned by customers (registration number is unique) |
| `service_bookings` | Service requests with status |
| `service_jobs` | Work record of a booking: staff, dates, notes |
| `parts` | Parts catalogue with price and stock |
| `service_parts` | Parts used in a service, with the price at the time of use |
| `labour` | Labour charges of a service |
| `invoices` | Bill of a completed service, totals stored at generation |
| `payments` | Payments received against an invoice |

Main relationships:

- A customer has many vehicles and many bookings
- A vehicle has many bookings (its service history)
- A booking has one service job, and a job has one invoice
- A job has many parts used and many labour lines
- An invoice has payments

Key rules in the database: primary and foreign keys on every relationship, unique phone, registration number, part number and invoice number, and check constraints so that price, stock, quantity, hours and payment amount cannot be negative.

## Security

- Passwords hashed with PBKDF2-SHA256
- Session login with 30-minute inactivity timeout, HttpOnly and SameSite cookies
- CSRF token on every form
- Role-based access control on every protected page
- Parameterised queries through the SQLAlchemy ORM
- Server-side validation of all input
- Secret key and database password kept in `.env`, not in the code

## Limitations

- An invoice is settled with one full payment (no partial payments)
- No user management page (staff accounts are created with the command above)
- No separate reports page or charts
- Designed for one service center on one computer

## Future improvements

- Partial and advance payments
- User management page (add staff, reset passwords)
- Reports page with charts
- PDF invoice and email
- SMS or WhatsApp service reminders
- Customer portal with online booking
- Supplier and purchase order management
- REST API and mobile app
- Cloud deployment (for example AWS) with database backups
- Automated tests

## Author

Developed by Sumit Ganesh Telangre, B.Tech Computer Science and Engineering, JSPM University, Pune.