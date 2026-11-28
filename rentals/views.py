from urllib.parse import urlencode

from django.shortcuts import redirect, render
from django.urls import reverse

from .booking import overlapping
from .forms import SearchForm
from .models import Car
from .pricing import rental_days, trip_total_try, try_to_usd


def search(request):
    """The home page: choose Istanbul and dates (R1, R2)."""
    if request.GET.get("change"):
        # "Change dates" from the car list: show the dates filled in, without checking them yet.
        initial = {
            "pickup_date": request.GET.get("pickup_date", ""),
            "return_date": request.GET.get("return_date", ""),
        }
        return render(request, "rentals/search.html", {"form": SearchForm(initial=initial)})

    if not any(key in request.GET for key in SearchForm.KEYS):
        # First visit (even with unrelated links like ?utm_source=): an empty form, no errors.
        return render(request, "rentals/search.html", {"form": SearchForm()})

    form = SearchForm(request.GET)
    if form.is_valid():
        dates = {
            "pickup_date": form.cleaned_data["pickup_date"].isoformat(),
            "return_date": form.cleaned_data["return_date"].isoformat(),
        }
        return redirect(f"{reverse('car_list')}?{urlencode(dates)}")
    # Show the page again with the friendly errors and the dates kept.
    return render(request, "rentals/search.html", {"form": form})


def car_list(request):
    """Every car for the chosen dates, each marked available or not (R3)."""
    form = SearchForm(request.GET)
    if not form.is_valid():
        # No dates, or bad ones: back to Search, which shows any errors.
        query = request.GET.urlencode()
        return redirect(f"{reverse('search')}?{query}" if query else reverse("search"))

    pickup_date = form.cleaned_data["pickup_date"]
    return_date = form.cleaned_data["return_date"]

    # Each car with a flag. The same overlap rule the booking uses (story 2),
    # so the list and the booking can never disagree.
    cars = []
    for car in Car.objects.all():
        car.available = not overlapping(car, pickup_date, return_date).exists()
        # Prices from the one pricing module (story 2), so the card shows
        # exactly what a booking would store.
        car.daily_usd = try_to_usd(car.daily_rate_try)
        car.total_try = trip_total_try(car, pickup_date, return_date)
        car.total_usd = try_to_usd(car.total_try)
        cars.append(car)

    change_dates_url = reverse("search") + "?" + urlencode({
        "change": "1",
        "pickup_date": pickup_date.isoformat(),
        "return_date": return_date.isoformat(),
    })
    return render(
        request,
        "rentals/car_list.html",
        {
            "cars": cars,
            "pickup_date": pickup_date,
            "return_date": return_date,
            "days": rental_days(pickup_date, return_date),
            "change_dates_url": change_dates_url,
        },
    )
