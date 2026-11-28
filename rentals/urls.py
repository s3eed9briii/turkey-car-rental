from django.urls import path

from . import views

urlpatterns = [
    # For now the car list is the home page; story 4 makes Search the home page.
    path("", views.car_list, name="car_list"),
]
