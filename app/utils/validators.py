import re
from datetime import date

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from app.models import FUEL_TYPES, PAYMENT_METHODS, SERVICE_TYPES, VEHICLE_TYPES, Customer, Part, Vehicle

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MOBILE_PATTERN = re.compile(r"^[6-9]\d{9}$")
# MH12AB1234, MH12A1234 and the newer 22BH1234AA format
REGISTRATION_PATTERNS = [
    re.compile(r"^[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{4}$"),
    re.compile(r"^\d{2}BH\d{4}[A-Z]{1,2}$"),
]


def normalize_phone(raw):
    """Keep only the 10 digit mobile number (removes spaces, dashes, +91, leading 0)."""
    digits = re.sub(r"[\s\-]", "", raw or "")
    if digits.startswith("+91"):
        digits = digits[3:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits


def normalize_registration(raw):
    return re.sub(r"[\s\-]", "", raw or "").upper()


def to_int(text):
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


def validate_customer(form, customer=None):
    """Returns (clean_data, errors). `customer` is the record being edited, if any."""
    errors = {}
    name = form.get("name", "").strip()
    phone = normalize_phone(form.get("phone", ""))
    email = form.get("email", "").strip().lower()
    address = form.get("address", "").strip()

    if len(name) < 2:
        errors["name"] = "Enter the customer's name (at least 2 characters)."
    elif len(name) > 100:
        errors["name"] = "Name is too long (maximum 100 characters)."

    if not MOBILE_PATTERN.match(phone):
        errors["phone"] = "Enter a valid 10 digit mobile number."
    else:
        duplicate = Customer.query.filter_by(phone=phone).first()
        if duplicate and (customer is None or duplicate.id != customer.id):
            errors["phone"] = f"This number already belongs to {duplicate.name}."

    if email and (len(email) > 120 or not EMAIL_PATTERN.match(email)):
        errors["email"] = "Enter a valid email address."

    if len(address) > 500:
        errors["address"] = "Address is too long (maximum 500 characters)."

    data = {"name": name, "phone": phone, "email": email or None, "address": address or None}
    return data, errors


def validate_vehicle(form, vehicle=None):
    """Returns (clean_data, errors). `vehicle` is the record being edited, if any."""
    errors = {}
    customer_id = to_int(form.get("customer_id"))
    registration = normalize_registration(form.get("registration_number", ""))
    vehicle_type = form.get("vehicle_type", "")
    brand = form.get("brand", "").strip()
    model = form.get("model", "").strip()
    year = to_int(form.get("manufacturing_year"))
    fuel_type = form.get("fuel_type", "")

    if customer_id is None or not Customer.query.get(customer_id):
        errors["customer_id"] = "Select the vehicle owner."
    elif vehicle and vehicle.bookings and customer_id != vehicle.customer_id:
        errors["customer_id"] = "Owner cannot be changed because this vehicle already has service records."

    if not any(pattern.match(registration) for pattern in REGISTRATION_PATTERNS):
        errors["registration_number"] = "Enter a valid registration number, for example MH12AB1234."
    else:
        duplicate = Vehicle.query.filter_by(registration_number=registration).first()
        if duplicate and (vehicle is None or duplicate.id != vehicle.id):
            errors["registration_number"] = "A vehicle with this registration number already exists."

    if vehicle_type not in VEHICLE_TYPES:
        errors["vehicle_type"] = "Select the vehicle type."
    if not brand or len(brand) > 50:
        errors["brand"] = "Enter the brand (maximum 50 characters)."
    if not model or len(model) > 50:
        errors["model"] = "Enter the model (maximum 50 characters)."

    latest_year = date.today().year + 1
    if year is None or not 1980 <= year <= latest_year:
        errors["manufacturing_year"] = f"Enter a year between 1980 and {latest_year}."
    if fuel_type not in FUEL_TYPES:
        errors["fuel_type"] = "Select the fuel type."

    data = {
        "customer_id": customer_id, "registration_number": registration,
        "vehicle_type": vehicle_type, "brand": brand, "model": model,
        "manufacturing_year": year, "fuel_type": fuel_type,
    }
    return data, errors



def parse_date(text):
    try:
        return date.fromisoformat((text or "").strip())
    except ValueError:
        return None


def validate_booking(form):
    """Returns (clean_data, errors) for a new service booking."""
    errors = {}
    vehicle_id = to_int(form.get("vehicle_id"))
    vehicle = Vehicle.query.filter_by(id=vehicle_id).first() if vehicle_id else None
    service_type = form.get("service_type", "")
    preferred_date = parse_date(form.get("preferred_date"))
    problem = form.get("problem_description", "").strip()

    if vehicle is None:
        errors["vehicle_id"] = "Select the vehicle."
    if service_type not in SERVICE_TYPES:
        errors["service_type"] = "Select the service type."
    if preferred_date is None:
        errors["preferred_date"] = "Enter a valid date."
    elif preferred_date < date.today():
        errors["preferred_date"] = "Preferred date cannot be in the past."
    if len(problem) > 1000:
        errors["problem_description"] = "Problem description is too long (maximum 1000 characters)."
    elif service_type == "Other" and not problem:
        errors["problem_description"] = "Please describe the problem for an 'Other' service."

    data = {
        "vehicle_id": vehicle.id if vehicle else None,
        "customer_id": vehicle.customer_id if vehicle else None,
        "service_type": service_type,
        "preferred_date": preferred_date,
        "problem_description": problem or None,
    }
    return data, errors


def validate_part_use(form):
    """Returns (data, errors) for adding a part to a service. Checks the available stock."""
    errors = {}
    part_id = to_int(form.get("part_id"))
    part = Part.query.filter_by(id=part_id).first() if part_id else None
    quantity = to_int(form.get("quantity", "").strip())

    if part is None:
        errors["part_id"] = "Select a part."
    if quantity is None or quantity < 1:
        errors["quantity"] = "Quantity must be a whole number of 1 or more."
    elif part is not None and quantity > part.stock_quantity:
        errors["quantity"] = f"Only {part.stock_quantity} of {part.part_name} in stock."
    return {"part": part, "quantity": quantity}, errors


def validate_labour(form):
    """Returns (data, errors) for a labour charge."""
    errors = {}
    description = form.get("description", "").strip()
    hours = parse_money(form.get("hours"))
    rate = parse_money(form.get("hourly_rate"))

    if len(description) < 2 or len(description) > 200:
        errors["description"] = "Enter the labour description (2 to 200 characters)."
    if hours is None or hours <= 0 or hours > 100:
        errors["hours"] = "Hours must be more than 0 and at most 100."
    if rate is None or rate < 0 or rate > 100000:
        errors["hourly_rate"] = "Hourly rate must be between 0 and 100000."
    return {"description": description, "hours": hours, "hourly_rate": rate}, errors



def parse_money(text):
    """Convert text like '2400' or '2,400.50' to a Decimal with 2 places, or None if invalid."""
    try:
        value = Decimal((text or "").replace(",", "").strip())
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_part(form, part=None):
    """Returns (clean_data, errors). `part` is the record being edited, if any."""
    errors = {}
    name = form.get("part_name", "").strip()
    number = form.get("part_number", "").strip().upper()
    price = parse_money(form.get("price"))
    stock = to_int(form.get("stock_quantity", "").strip())

    if not name or len(name) > 100:
        errors["part_name"] = "Enter the part name (maximum 100 characters)."

    if not number or len(number) > 50:
        errors["part_number"] = "Enter the part number (maximum 50 characters)."
    else:
        duplicate = Part.query.filter_by(part_number=number).first()
        if duplicate and (part is None or duplicate.id != part.id):
            errors["part_number"] = f"This part number is already used by {duplicate.part_name}."

    if price is None:
        errors["price"] = "Enter a valid price, for example 2400 or 2400.50."
    elif price < 0:
        errors["price"] = "Price cannot be negative."
    elif price > Decimal("9999999.99"):
        errors["price"] = "Price is too large."

    if stock is None or stock < 0 or stock > 100000:
        errors["stock_quantity"] = "Enter the stock as a whole number (0 or more)."

    data = {"part_name": name, "part_number": number, "price": price, "stock_quantity": stock}
    return data, errors



def validate_payment(form):
    """Returns (data, errors) for recording a payment."""
    errors = {}
    method = form.get("payment_method", "")
    reference = form.get("transaction_reference", "").strip()

    if method not in PAYMENT_METHODS:
        errors["payment_method"] = "Select the payment method."
    if len(reference) > 60:
        errors["transaction_reference"] = "Transaction reference is too long (maximum 60 characters)."
    elif method == "UPI" and not reference:
        errors["transaction_reference"] = "Enter the UPI transaction reference."
    return {"payment_method": method, "transaction_reference": reference or None}, errors