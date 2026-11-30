"""Views, one module per side: tourist.py (/) and office.py (/office/).

The office views are imported by office_urls.py directly."""
from .tourist import account, back_to_search, booking, brands_page, car_detail, car_quote, booking_cancel, car_list, legal_page, map_page, trips, confirmation, reserve, search  # noqa: F401
