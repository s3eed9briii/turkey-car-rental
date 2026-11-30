from django.urls import path

from . import views

urlpatterns = [
    path("", views.search, name="search"),  # the home page
    path("cars/", views.car_list, name="car_list"),
    path("cars/<int:car_id>/", views.car_detail, name="car_detail"),
    path("cars/<int:car_id>/reserve/", views.reserve, name="reserve"),
    path("cars/<int:car_id>/quote/", views.car_quote, name="car_quote"),
    # No id in this address: the visitor's own booking is found through their session.
    path("reservation/confirmed/", views.confirmation, name="confirmation"),
    # The tourist's private link from the confirmation email (AD-9).
    path("booking/<str:token>/", views.booking, name="booking"),
    path("booking/<str:token>/cancel/", views.booking_cancel, name="booking_cancel"),
    path("account/", views.account, name="account"),
    path("trips/", views.trips, name="trips"),  # old address: goes to My account
    path("map/", views.map_page, name="map"),
    path("brands/", views.brands_page, name="brands"),
    path("privacy/", views.legal_page, {"page": "privacy"}, name="privacy"),
    path("terms/", views.legal_page, {"page": "terms"}, name="terms"),
    path("contact/", views.legal_page, {"page": "contact"}, name="contact"),
]
