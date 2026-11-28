from django.urls import path

from . import views

urlpatterns = [
    path("", views.search, name="search"),  # the home page
    path("cars/", views.car_list, name="car_list"),
    path("cars/<int:car_id>/reserve/", views.reserve, name="reserve"),
    # No id in this address: the visitor's own booking is found through their session.
    path("reservation/confirmed/", views.confirmation, name="confirmation"),
]
