"""Office pages, mounted at /office/ with the "office" namespace."""
from django.urls import path

from .views import office

app_name = "office"

urlpatterns = [
    path("apply/", office.apply, name="apply"),
    path("apply/done/", office.apply_done, name="apply_done"),
]
