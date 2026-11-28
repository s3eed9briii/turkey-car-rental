from django.shortcuts import render

from .models import Car


def car_list(request):
    """Show every car with its four terms. Prices and dates come in later stories."""
    cars = Car.objects.all()
    return render(request, "rentals/car_list.html", {"cars": cars})
