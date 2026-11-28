from django.urls import path

from . import views

urlpatterns = [
    path("", views.search, name="search"),  # the home page
    path("cars/", views.car_list, name="car_list"),
]
