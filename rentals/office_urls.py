"""Office pages, mounted at /office/ with the "office" namespace."""
from django.urls import path

from .views import office

app_name = "office"

urlpatterns = [
    path("apply/", office.apply, name="apply"),
    path("apply/done/", office.apply_done, name="apply_done"),
    # Only the link from the email is routed; there is no public "forgot password" page.
    path("set-password/<uidb64>/<token>/", office.SetPasswordView.as_view(), name="set_password"),
    path("set-password/done/", office.set_password_done, name="set_password_done"),
]
