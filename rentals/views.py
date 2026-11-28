from urllib.parse import urlencode

from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import SearchForm
from .models import Car


def search(request):
    """The home page: choose Istanbul and dates (R1, R2)."""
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
    """Every car for the chosen dates. Availability and prices come in stories 5-6."""
    form = SearchForm(request.GET)
    if not form.is_valid():
        # No dates, or bad ones: back to Search, which shows any errors.
        query = request.GET.urlencode()
        return redirect(f"{reverse('search')}?{query}" if query else reverse("search"))

    cars = Car.objects.all()
    return render(
        request,
        "rentals/car_list.html",
        {
            "cars": cars,
            "pickup_date": form.cleaned_data["pickup_date"],
            "return_date": form.cleaned_data["return_date"],
        },
    )
