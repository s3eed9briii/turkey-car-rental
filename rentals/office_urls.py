"""Office pages, mounted at /office/ with the "office" namespace."""
from django.urls import path

from .views import office

app_name = "office"

urlpatterns = [
    path("", office.home, name="home"),
    path("cars/", office.cars, name="cars"),
    path("cars/new/", office.car_add, name="car_add"),
    path("cars/<int:car_id>/edit/", office.car_edit, name="car_edit"),
    path("apply/", office.apply, name="apply"),
    path("apply/done/", office.apply_done, name="apply_done"),
    path("login/", office.LoginView.as_view(), name="login"),
    path("logout/", office.LogoutView.as_view(), name="logout"),
    # Only the link from the email is routed; there is no public "forgot password" page.
    path("set-password/<uidb64>/<token>/", office.SetPasswordView.as_view(), name="set_password"),
    path("set-password/done/", office.set_password_done, name="set_password_done"),
]
