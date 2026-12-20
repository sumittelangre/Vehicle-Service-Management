from datetime import datetime

# Which status a booking may move to from its current status
NEXT_STATUSES = {
    "Booked": ["Confirmed", "Cancelled"],
    "Confirmed": ["In Service", "Cancelled"],
    "In Service": ["Completed"],
    "Completed": ["Delivered"],
    "Cancelled": [],
    "Delivered": [],
}


def allowed_next(status):
    return NEXT_STATUSES.get(status, [])


def apply_status_change(booking, new_status):
    """Change the booking and job status. Returns an error message, or None if it worked."""
    if new_status not in allowed_next(booking.status):
        return f"A booking that is '{booking.status}' cannot be changed to '{new_status}'."

    job = booking.job
    if new_status == "In Service" and job.assigned_staff is None:
        return "Assign a staff member before starting the service."
    if new_status == "Completed" and not (job.parts_used or job.labour_items):
        return "Add parts or labour charges before completing the service."
    if new_status == "Delivered" and not (job.invoice and job.invoice.payment_status == "Paid"):
        return "The vehicle can be delivered only after the invoice is fully paid."

    if new_status == "In Service":
        job.start_date = datetime.now()
    elif new_status == "Completed":
        job.completion_date = datetime.now()

    booking.status = new_status
    job.status = new_status
    return None