from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, login_manager

ROLE_ADMIN = "admin"
ROLE_STAFF = "staff"

SERVICE_TYPES = [
    "General Service", "Oil Change", "Brake Service", "AC Service",
    "Battery Check", "Wheel Alignment", "Engine Check", "Other",
]
BOOKING_STATUSES = ["Booked", "Confirmed", "In Service", "Completed", "Cancelled", "Delivered"]
VEHICLE_TYPES = ["Car", "Bike", "Scooter", "Auto Rickshaw", "Truck", "Other"]
FUEL_TYPES = ["Petrol", "Diesel", "CNG", "Electric", "Hybrid"]
PAYMENT_METHODS = ["Cash", "UPI", "Card", "Other"]
PAYMENT_STATUSES = ["Pending", "Partially Paid", "Paid"]

# Same table options for every table (InnoDB is needed for foreign keys)
MYSQL_OPTIONS = {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"}


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default=ROLE_STAFF)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (
        db.CheckConstraint("role IN ('admin', 'staff')", name="ck_users_role"),
        MYSQL_OPTIONS,
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == ROLE_ADMIN


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False, unique=True)
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    vehicles = db.relationship("Vehicle", back_populates="customer")
    bookings = db.relationship("ServiceBooking", back_populates="customer",
                               order_by="ServiceBooking.preferred_date.desc()")

    __table_args__ = (MYSQL_OPTIONS,)


class Vehicle(db.Model):
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    registration_number = db.Column(db.String(15), nullable=False, unique=True)
    vehicle_type = db.Column(db.String(20), nullable=False)
    brand = db.Column(db.String(50), nullable=False)
    model = db.Column(db.String(50), nullable=False)
    manufacturing_year = db.Column(db.Integer, nullable=False)
    fuel_type = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    customer = db.relationship("Customer", back_populates="vehicles")
    bookings = db.relationship("ServiceBooking", back_populates="vehicle",
                               order_by="ServiceBooking.preferred_date.desc()")

    __table_args__ = (
        db.CheckConstraint("manufacturing_year >= 1950", name="ck_vehicles_year"),
        MYSQL_OPTIONS,
    )


class ServiceBooking(db.Model):
    __tablename__ = "service_bookings"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False)
    booking_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    preferred_date = db.Column(db.Date, nullable=False)
    service_type = db.Column(db.String(50), nullable=False)
    problem_description = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default="Booked")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    customer = db.relationship("Customer", back_populates="bookings")
    vehicle = db.relationship("Vehicle", back_populates="bookings")
    job = db.relationship("ServiceJob", back_populates="booking", uselist=False)

    __table_args__ = (MYSQL_OPTIONS,)


class ServiceJob(db.Model):
    __tablename__ = "service_jobs"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("service_bookings.id"), nullable=False, unique=True)
    assigned_staff = db.Column(db.Integer, db.ForeignKey("users.id"))
    start_date = db.Column(db.DateTime)
    completion_date = db.Column(db.DateTime)
    service_notes = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default="Confirmed")

    booking = db.relationship("ServiceBooking", back_populates="job")
    staff = db.relationship("User")
    parts_used = db.relationship("ServicePart", back_populates="job", cascade="all, delete-orphan")
    labour_items = db.relationship("Labour", back_populates="job", cascade="all, delete-orphan")
    invoice = db.relationship("Invoice", back_populates="job", uselist=False)

    __table_args__ = (MYSQL_OPTIONS,)

    @property
    def parts_total(self):
        return sum((item.line_total for item in self.parts_used), 0)

    @property
    def labour_total(self):
        return sum((item.line_total for item in self.labour_items), 0)


class Part(db.Model):
    __tablename__ = "parts"

    id = db.Column(db.Integer, primary_key=True)
    part_name = db.Column(db.String(100), nullable=False)
    part_number = db.Column(db.String(50), nullable=False, unique=True)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ = (
        db.CheckConstraint("price >= 0", name="ck_parts_price"),
        db.CheckConstraint("stock_quantity >= 0", name="ck_parts_stock"),
        MYSQL_OPTIONS,
    )


class ServicePart(db.Model):
    __tablename__ = "service_parts"

    id = db.Column(db.Integer, primary_key=True)
    service_job_id = db.Column(db.Integer, db.ForeignKey("service_jobs.id"), nullable=False)
    part_id = db.Column(db.Integer, db.ForeignKey("parts.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)  # price at the time of use

    job = db.relationship("ServiceJob", back_populates="parts_used")
    part = db.relationship("Part")

    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_service_parts_quantity"),
        db.CheckConstraint("unit_price >= 0", name="ck_service_parts_price"),
        MYSQL_OPTIONS,
    )

    @property
    def line_total(self):
        return self.quantity * self.unit_price


class Labour(db.Model):
    __tablename__ = "labour"

    id = db.Column(db.Integer, primary_key=True)
    service_job_id = db.Column(db.Integer, db.ForeignKey("service_jobs.id"), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    hours = db.Column(db.Numeric(5, 2), nullable=False)
    hourly_rate = db.Column(db.Numeric(10, 2), nullable=False)

    job = db.relationship("ServiceJob", back_populates="labour_items")

    __table_args__ = (
        db.CheckConstraint("hours > 0", name="ck_labour_hours"),
        db.CheckConstraint("hourly_rate >= 0", name="ck_labour_rate"),
        MYSQL_OPTIONS,
    )

    @property
    def line_total(self):
        return (self.hours * self.hourly_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    service_job_id = db.Column(db.Integer, db.ForeignKey("service_jobs.id"), nullable=False, unique=True)
    invoice_number = db.Column(db.String(20), nullable=False, unique=True)
    parts_total = db.Column(db.Numeric(10, 2), nullable=False)
    labour_total = db.Column(db.Numeric(10, 2), nullable=False)
    tax = db.Column(db.Numeric(10, 2), nullable=False)
    grand_total = db.Column(db.Numeric(10, 2), nullable=False)
    payment_status = db.Column(db.String(20), nullable=False, default="Pending")
    generated_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    job = db.relationship("ServiceJob", back_populates="invoice")
    payments = db.relationship("Payment", back_populates="invoice")

    __table_args__ = (MYSQL_OPTIONS,)

    @property
    def amount_paid(self):
        return sum((payment.amount for payment in self.payments), 0)

    @property
    def balance(self):
        return self.grand_total - self.amount_paid


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_method = db.Column(db.String(20), nullable=False)
    payment_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    transaction_reference = db.Column(db.String(60))

    invoice = db.relationship("Invoice", back_populates="payments")

    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_payments_amount"),
        MYSQL_OPTIONS,
    )
