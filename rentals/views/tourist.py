from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from ..booking import (
    BookingUnavailable, CarNotListed, PriceChanged, TooLateToCancel,
    add_today_status, cancel_reservation, create_reservation, is_available, taken_periods, with_availability,
)
from ..districts import AIRPORTS, ASIAN_SIDE, DISTRICT_CENTRES, DISTRICT_NAMES, DISTRICTS, POPULAR
from ..forms import DetailsForm, ReservationForm, SearchForm
from ..models import Car, Reservation
from ..pricing import rental_days, trip_total_try, try_to_usd


DATES_TAKEN = "taken"  # reserve.html turns these into the message
CAR_GONE = "gone"


def dates_query(pickup_date, return_date, district="", brand=""):
    """The search as a URL query, e.g. "district=kadikoy&pickup_date=2026-12-04&return_date=2026-12-06"."""
    query = {"district": district} if district else {}
    if brand:
        query["brand"] = brand
    query.update({"pickup_date": pickup_date.isoformat(), "return_date": return_date.isoformat()})
    return urlencode(query)


def back_to_search(request):
    """Back to Search with the same query, so Search can show why the dates were refused."""
    query = request.GET.urlencode()
    return redirect(f"{reverse('search')}?{query}" if query else reverse("search"))


def add_prices(car, pickup_date, return_date):
    """Attach the prices from the one pricing module (pricing.py) to a car."""
    car.daily_usd = try_to_usd(car.daily_rate_try)
    car.total_try = trip_total_try(car, pickup_date, return_date)
    car.total_usd = try_to_usd(car.total_try)
    return car


# Shown as picture tiles on the home page: where most tourists start.
# (district, tile title, small line, picture: "plane" or "car")
PICKUP_TILES = [
    ("arnavutkoy", "Istanbul Airport", "IST · Arnavutköy", "plane"),
    ("pendik", "Sabiha Gökçen", "SAW airport · Pendik", "plane"),
    ("beyoglu", "Taksim · Galata", "Beyoğlu", "car"),
    ("fatih", "Sultanahmet", "Old city · Fatih", "car"),
    ("kadikoy", "Kadıköy", "Asian side", "car"),
    ("besiktas", "Beşiktaş", "By the Bosphorus", "car"),
]
HOME_CARS = 8


def map_points():
    """One map pin per district with bookable cars: where, how many, and a link to search there."""
    counts = (Car.objects.listed().exclude(office__district="")
              .values("office__district").annotate(cars=Count("id")).order_by("office__district"))
    search = reverse("search")
    points = []
    for row in counts:
        slug = row["office__district"]
        if slug in DISTRICT_CENTRES:
            lat, lng = DISTRICT_CENTRES[slug]
            car = (Car.objects.listed().filter(office__district=slug).prefetch_related("photos")
                   .order_by("daily_rate_try").first())  # the cheapest car there, shown on the card
            photo = car.photos.first() if car else None
            points.append({"slug": slug, "name": DISTRICT_NAMES[slug], "lat": lat, "lng": lng, "cars": row["cars"],
                           "url": f"{reverse('car_list')}?district={slug}",
                           "car": {"name": car.name, "transmission": car.transmission, "seats": car.seats,
                                   "price": f"{car.daily_rate_try:,} TRY",
                                   "photo": photo.image.url if photo else ""} if car else None})
    return points


def brands_page(request):
    """Every car brand on Rota, with its logo and how many cars; a brand opens its cars."""
    return render(request, "rentals/brands.html", {"brands": brands_of(Car.objects.listed())})


def map_page(request):
    """The Map tab: every district with cars on a full-screen map."""
    return render(request, "rentals/map.html", {"map_points": map_points(),
                                                # ?map=rota: Google refused (key, billing), so Rota's own map
                                                "google_js_key": "" if request.GET.get("map") == "rota"
                                                else settings.GOOGLE_MAPS_JS_KEY})


def district_picker_data(for_office=False):
    """What the district picker sheet lists: groups of districts with how many cars each has.
    For an office signing up: no "All of Istanbul" row and no car counts."""
    counts = dict(Car.objects.listed().exclude(office__district="").values("office__district")
                  .annotate(n=Count("id")).values_list("office__district", "n"))

    def row(slug, name=None, sub=None):
        label = DISTRICT_NAMES[slug]
        main, _, extra = label.partition(" (")
        row = {"value": slug, "name": name or main, "sub": sub if sub is not None else extra.rstrip(")")}
        if not for_office:
            row["cars"] = counts.get(slug, 0)
        return row

    others = [slug for slug, _ in DISTRICTS]
    return {
        "title": "Your district" if for_office else "Pick-up place",
        "all": None if for_office else {"value": "", "name": "All of Istanbul", "sub": "Every district", "cars": sum(counts.values())},
        "groups": [
            {"title": "Airports", "rows": [row(s, n, sub) for s, n, sub in AIRPORTS]},
            {"title": "Popular", "rows": [row(s) for s in POPULAR]},
            {"title": "European side", "rows": [row(s) for s in others if s not in ASIAN_SIDE]},
            {"title": "Asian side", "rows": [row(s) for s in others if s in ASIAN_SIDE]},
        ],
    }


def home_page(request, form):
    """The home page: search card, quick districts and a few of the cars on Rota."""
    listed = Car.objects.listed()
    cars = list(listed.select_related("office").prefetch_related("photos").order_by("-id")[:HOME_CARS])
    for car in cars:
        car.daily_usd = try_to_usd(car.daily_rate_try)
    add_today_status(cars)
    return render(request, "rentals/search.html", {
        "form": form,
        "cars": cars,
        "pickup_tiles": PICKUP_TILES,
        "map_points": map_points(),
        "brands": brands_of(listed),
        "district_picker": district_picker_data(),
    })


def search(request):
    """The home page: choose a district and dates (R9)."""
    if request.GET.get("change"):
        # "Change search" from the car list, or a district picked on the home page:
        # show it filled in, without checking it yet.
        initial = {key: request.GET.get(key, "") for key in SearchForm.KEYS}
        return home_page(request, SearchForm(initial=initial))

    if not any(key in request.GET for key in SearchForm.KEYS):
        # First visit (even with unrelated links like ?utm_source=): an empty form, no errors.
        return home_page(request, SearchForm())

    form = SearchForm(request.GET)
    if form.is_valid():
        query = dates_query(form.cleaned_data["pickup_date"], form.cleaned_data["return_date"],
                            form.cleaned_data["district"], form.cleaned_data["brand"])
        return redirect(f"{reverse('car_list')}?{query}")
    # Show the page again with the friendly errors and the dates kept.
    return home_page(request, form)


def browse_cars(request):
    """The car list without dates (from See all, a brand, a place or the map): every listed
    car with its daily price; the tourist picks dates on the car's page."""
    district = request.GET.get("district", "")
    district = district if district in DISTRICT_NAMES else ""
    brand = request.GET.get("brand", "").strip()[:40]
    listed = Car.objects.listed().select_related("office").prefetch_related("photos").order_by("daily_rate_try")
    if district:
        listed = listed.filter(office__district=district)
    if brand:
        listed = listed.filter(name__istartswith=f"{brand} ")
    cars = []
    for car in listed:
        car.daily_usd = try_to_usd(car.daily_rate_try)
        car.detail_url = reverse("car_detail", args=[car.id])
        cars.append(car)
    add_today_status(cars)
    keep = {k: v for k, v in (("district", district), ("brand", brand)) if v}
    return render(request, "rentals/car_list.html", {
        "cars": cars,
        "browsing": True,
        "change_dates_url": f"{reverse('search')}?{urlencode({'change': 1, **keep})}#search",
        "district_name": DISTRICT_NAMES.get(district, ""),
        "all_istanbul_url": f"{reverse('car_list')}?{urlencode({'brand': brand})}" if brand else reverse("car_list"),
        "brand": brand,
        "all_brands_url": f"{reverse('car_list')}?{urlencode({'district': district})}" if district else reverse("car_list"),
    })


def car_list(request):
    """Every car for the chosen dates, each marked available or not (R3).
    Without any dates it shows every car to browse (browse_cars)."""
    if not request.GET.get("pickup_date") and not request.GET.get("return_date"):
        return browse_cars(request)
    form = SearchForm(request.GET)
    if not form.is_valid():
        # No dates, or bad ones: back to Search, which shows any errors.
        return back_to_search(request)

    pickup_date = form.cleaned_data["pickup_date"]
    return_date = form.cleaned_data["return_date"]
    district = form.cleaned_data["district"]
    brand = form.cleaned_data["brand"]
    query = dates_query(pickup_date, return_date)

    # Each car with a flag, from the same overlap rule the booking uses (booking.py),
    # worked out for all cars in one query.
    cars = []
    listed = Car.objects.listed().select_related("office").prefetch_related("photos")
    if district:
        listed = listed.filter(office__district=district)
    if brand:
        listed = listed.filter(name__istartswith=f"{brand} ")
    for car in with_availability(listed, pickup_date, return_date):
        car.available = not (car.booked or car.blocked)
        add_prices(car, pickup_date, return_date)
        car.reserve_url = f"{reverse('reserve', args=[car.id])}?{query}"
        car.detail_url = f"{reverse('car_detail', args=[car.id])}?{query}"
        cars.append(car)

    change_dates_url = f"{reverse('search')}?change=1&{dates_query(pickup_date, return_date, district, brand)}"
    return render(
        request,
        "rentals/car_list.html",
        {
            "cars": cars,
            "pickup_date": pickup_date,
            "return_date": return_date,
            "days": rental_days(pickup_date, return_date),
            "change_dates_url": change_dates_url,
            "district_name": DISTRICT_NAMES.get(district, ""),
            "all_istanbul_url": f"{reverse('car_list')}?{query}",
            "brand": brand,
            "all_brands_url": f"{reverse('car_list')}?{dates_query(pickup_date, return_date, district)}",
        },
    )


def reserve(request, car_id):
    """The booking form for one car and the chosen dates (R8, R10)."""
    car = get_object_or_404(Car.objects.listed().select_related("office"), pk=car_id)
    dates = SearchForm(request.GET)
    if not dates.is_valid():
        # The dates are part of the address; without valid ones start again at Search,
        # which shows why (e.g. the pickup day passed at midnight while the form was open).
        return back_to_search(request)
    pickup_date = dates.cleaned_data["pickup_date"]
    return_date = dates.cleaned_data["return_date"]
    add_prices(car, pickup_date, return_date)

    unavailable = ""  # or the message saying why this car can't be booked
    price_changed = False
    if request.method == "POST":
        form = ReservationForm(request.POST)
        if form.is_valid():
            try:
                reservation = create_reservation(
                    car, pickup_date, return_date,
                    form.cleaned_data["name"], form.cleaned_data["email"],
                    shown_total_try=form.cleaned_data["shown_total_try"],
                )
            except PriceChanged:
                # The office changed the price while the form was open: show the new one.
                price_changed = True
                form = ReservationForm(initial={**form.cleaned_data, "shown_total_try": car.total_try})
            except CarNotListed:
                # Removed, or its office paused, while the form was open.
                unavailable = CAR_GONE
            except BookingUnavailable:
                # Someone else booked it first: stay here, keep the details, save nothing.
                unavailable = DATES_TAKEN
            else:
                # Remember the booking in this visitor's session only, then
                # redirect so a reload never books twice.
                request.session["reservation_id"] = reservation.id
                remember_trip(request, reservation)
                request.session["my_details"] = {"name": reservation.name, "email": reservation.email}
                return redirect("confirmation")
        else:
            # Also say if the price changed meanwhile, then carry the current one.
            price_changed = form.data.get("shown_total_try") != str(car.total_try)
            form.data = form.data.copy()
            form.data["shown_total_try"] = str(car.total_try)
            # A field error: also say if the car is taken, so Anna isn't sent to fix a form that can't succeed.
            unavailable = "" if is_available(car, pickup_date, return_date) else DATES_TAKEN
    else:
        # Saved details (My account) fill the form in, so a returning tourist books in one tap.
        form = ReservationForm(initial={**request.session.get("my_details", {}), "shown_total_try": car.total_try})
        # Opened for a car that's already taken (e.g. an old link): show the same message.
        unavailable = "" if is_available(car, pickup_date, return_date) else DATES_TAKEN

    query = dates_query(pickup_date, return_date)
    return render(
        request,
        "rentals/reserve.html",
        {
            "car": car,
            "form": form,
            "pickup_date": pickup_date,
            "return_date": return_date,
            "days": rental_days(pickup_date, return_date),
            "unavailable": unavailable,
            "price_changed": price_changed,
            "photos": car.photos.all(),
            # The alert takes focus when the car is taken; otherwise the first field with an error.
            "focus_field": None if unavailable or price_changed else form.first_error_field,
            "form_action": f"{reverse('reserve', args=[car.id])}?{query}",
            "car_list_url": f"{reverse('car_list')}?{query}",
        },
    )


def confirmation(request):
    """The visitor's own saved booking, from the session only (R9, R11)."""
    reservation_id = request.session.get("reservation_id")
    reservation = Reservation.objects.filter(pk=reservation_id).select_related("car").first()
    if reservation is None:
        # Nothing booked in this browser: nothing to show.
        return redirect("search")
    return render(
        request,
        "rentals/confirmation.html",
        {
            "reservation": reservation,
            "photo": reservation.car.photos.first(),
            "days": rental_days(reservation.pickup_date, reservation.return_date),
        },
    )


@never_cache
def booking(request, token):
    """The tourist's own booking, found only by its secret token (AD-9).

    Never cached, and search engines are told not to index it.
    """
    reservation = get_object_or_404(Reservation, cancel_token=token)
    remember_trip(request, reservation)  # opened from the email: it shows in My trips too
    response = render(request, "rentals/booking.html", {
        "reservation": reservation,
        "days": rental_days(reservation.pickup_date, reservation.return_date),
    })
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@never_cache
def booking_cancel(request, token):
    """"Cancel your booking": a confirm step, then the cancel (R15, R16)."""
    reservation = get_object_or_404(Reservation, cancel_token=token)
    if request.method == "POST":
        try:
            if cancel_reservation(reservation, by=Reservation.CancelledBy.TOURIST):
                messages.success(request, "Your booking is cancelled.")
        except TooLateToCancel:
            pass  # the booking page explains and shows the office's phone
        return redirect("booking", token)
    if not reservation.tourist_can_cancel:
        return redirect("booking", token)
    response = render(request, "rentals/booking_cancel.html", {"reservation": reservation})
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


def legal_page(request, page):
    """Privacy notice, terms of use and contact page (R23)."""
    return render(request, f"rentals/legal/{page}.html", {
        "operator": settings.SITE_OPERATOR,
        "contact_email": settings.CONTACT_EMAIL,
        "legal_draft": not settings.LEGAL_TEXT_FINAL,
    })


MAX_TRIPS = 20


def remember_trip(request, reservation):
    """Keep this booking in "My trips" for this phone or browser (its session, 30 days)."""
    tokens = [t for t in request.session.get("my_trips", []) if t != reservation.cancel_token]
    request.session["my_trips"] = [reservation.cancel_token, *tokens][:MAX_TRIPS]


@never_cache
def account(request):
    """My account: the tourist's details and trips, kept on this phone (its session, 30 days).

    Tourists have no password: the details only fill in the booking form next time.
    """
    details = request.session.get("my_details", {})
    if request.method == "POST":
        if request.POST.get("action") == "forget":
            request.session.pop("my_details", None)
            messages.success(request, "You're signed out on this phone.")
            return redirect("account")
        form = DetailsForm(request.POST)
        if form.is_valid():
            request.session["my_details"] = {"name": form.cleaned_data["name"], "email": form.cleaned_data["email"]}
            messages.success(request, "Your details are saved." if details else "Your account is ready.")
            return redirect("account")
    else:
        form = DetailsForm(initial=details)

    tokens = request.session.get("my_trips", [])
    today = timezone.localdate()
    mine = Reservation.objects.filter(cancel_token__in=tokens).select_related("car")
    upcoming = sorted((r for r in mine if r.return_date >= today), key=lambda r: r.pickup_date)
    past = sorted((r for r in mine if r.return_date < today), key=lambda r: r.pickup_date, reverse=True)
    return render(request, "rentals/account.html", {
        "form": form, "details": details, "upcoming": upcoming, "past": past,
        "focus_field": form.first_error_field if form.is_bound else None,
    })


def trips(request):
    """Old "My trips" address: the trips are on My account now."""
    return redirect("account")


def short_district(label):
    """ "Beyoğlu (Taksim, Galata)" -> "Beyoğlu" """
    return label.split(" (")[0]


def brand_of(name):
    """A car's brand: the first word of its name ("Toyota Corolla" -> "Toyota")."""
    return name.split()[0] if name.split() else ""


def brands_of(cars):
    """Brands among these cars, most cars first: [("Toyota", 3), ...]."""
    counts = {}
    for name in cars.values_list("name", flat=True):
        brand = brand_of(name)
        if brand:
            counts[brand] = counts.get(brand, 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def taken_lines(car, pickup_date, return_date):
    """["Booked: Thu 10 Dec → Sun 13 Dec", "Closed by the office: …"] for the car page."""
    def day(d):
        return f"{d:%a} {d.day} {d:%b}"
    return [f"{'Booked' if kind == 'booked' else 'Closed by the office'}: {day(first)} → {day(last)}"
            for kind, first, last in taken_periods(car, pickup_date, return_date)]


def car_quote(request, car_id):
    """The car page asks this when the tourist picks dates: price and availability, as JSON,
    so the page updates without reloading."""
    car = get_object_or_404(Car.objects.listed(), pk=car_id)
    dates = SearchForm(request.GET)
    if not dates.is_valid():
        errors = [e for field in ("pickup_date", "return_date") for e in dates.errors.get(field, [])]
        return JsonResponse({"ok": False, "error": errors[0] if errors else "Please pick your dates"})
    pickup_date, return_date = dates.cleaned_data["pickup_date"], dates.cleaned_data["return_date"]
    add_prices(car, pickup_date, return_date)
    days = rental_days(pickup_date, return_date)
    return JsonResponse({
        "ok": True,
        "taken": taken_lines(car, pickup_date, return_date),
        "total": f"{car.total_try:,} TRY",
        "summary": f"{days} day{'s' if days != 1 else ''} · {pickup_date.day} {pickup_date:%b} → {return_date.day} {return_date:%b}",
        "available": is_available(car, pickup_date, return_date),
        "reserve_url": f"{reverse('reserve', args=[car.id])}?{dates_query(pickup_date, return_date)}",
        "query": dates_query(pickup_date, return_date),
    })


def car_detail(request, car_id):
    """One car: photos, specs, the office and where it is, and the price for the chosen dates."""
    car = get_object_or_404(Car.objects.listed().select_related("office").prefetch_related("photos"), pk=car_id)
    car.daily_usd = try_to_usd(car.daily_rate_try)
    dates = SearchForm(request.GET) if any(k in request.GET for k in ("pickup_date", "return_date")) else None
    add_today_status([car])
    context = {"car": car, "photos": list(car.photos.all()), "form": dates or SearchForm(),
               "brand": brand_of(car.name)}
    if dates is not None and dates.is_valid():
        pickup_date, return_date = dates.cleaned_data["pickup_date"], dates.cleaned_data["return_date"]
        add_prices(car, pickup_date, return_date)
        query = dates_query(pickup_date, return_date)
        context.update({
            "pickup_date": pickup_date, "return_date": return_date,
            "days": rental_days(pickup_date, return_date),
            "available": is_available(car, pickup_date, return_date),
            "reserve_url": f"{reverse('reserve', args=[car.id])}?{query}",
            "taken": taken_lines(car, pickup_date, return_date),
        })
    # Where to pick the car up, for Google Maps: the office's address in its district.
    place = ", ".join(x for x in (car.office.address, short_district(car.office.get_district_display()), "İstanbul") if x)
    context["directions_url"] = "https://www.google.com/maps/dir/?" + urlencode({"api": 1, "destination": place})
    if settings.GOOGLE_MAPS_EMBED_KEY:
        context["google_embed_url"] = "https://www.google.com/maps/embed/v1/place?" + urlencode(
            {"key": settings.GOOGLE_MAPS_EMBED_KEY, "q": place, "language": "en"})
    slug = car.office.district
    if slug in DISTRICT_CENTRES:
        lat, lng = DISTRICT_CENTRES[slug]
        context["map_points"] = [{"slug": slug, "name": DISTRICT_NAMES[slug], "lat": lat, "lng": lng, "cars": 1,
                                  "url": f"{reverse('car_list')}?district={slug}"}]
    return render(request, "rentals/car_detail.html", context)
