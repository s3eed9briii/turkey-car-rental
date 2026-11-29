"""Office pages at /office/. Apply, login and set-password are public; the rest use @office_required."""
from functools import partial, wraps

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy

from .. import offices
from ..forms import DUPLICATE_EMAIL, CarForm, OfficeApplyForm, OfficeLoginForm, OfficeSetPasswordForm
from ..models import Car, Office


def apply(request):
    """An office applies (R1); post-redirect-get to the thanks page."""
    # Bind on every POST, even an empty one, so a blank submit shows its errors.
    form = OfficeApplyForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        try:
            offices.apply(form)
        except IntegrityError:
            # Two applications with the same email at the same moment: the second loses.
            # Any other integrity error is a real bug, so let it through.
            if not Office.objects.filter(email__iexact=form.cleaned_data["email"]).exists():
                raise
            form.add_error("email", DUPLICATE_EMAIL)
        else:
            return redirect("office:apply_done")
    return render(request, "office/apply.html", {"form": form})


def apply_done(request):
    return render(request, "office/apply_done.html")


class SetPasswordView(auth_views.PasswordResetConfirmView):
    """The link in the approval email: the office chooses its password (AD-5).

    Django checks the one-time token, hides it from the address bar and refuses a
    used or expired link; we only restyle it.
    """

    form_class = OfficeSetPasswordForm
    template_name = "office/set_password.html"
    success_url = reverse_lazy("office:set_password_done")

    def get_user(self, uidb64):
        # Only an approved office's user: never the owner, never a suspended office.
        user = super().get_user(uidb64)
        office = getattr(user, "office", None)
        if office is None or office.status != Office.Status.APPROVED:
            return None
        return user


def set_password_done(request):
    return render(request, "office/set_password_done.html")


# ---- Logged-in office pages (AD-4) ----

def office_required(view=None, *, changes=False):
    """Every office page but apply, login and set-password uses this (AD-4).

    It sets request.office; views fetch only through it. Anonymous visitors go to
    the login page. Any other account (the owner, or an office not approved or
    suspended) gets 403 and is not logged out, so the owner's admin session stays.
    With changes=True (pages that change cars, photos or blocks) a suspended office
    gets 403 too: it may look, not change (R3).
    """
    if view is None:
        return partial(office_required, changes=changes)

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), reverse("office:login"))
        office = getattr(request.user, "office", None)
        if office is None or office.status not in Office.CAN_LOG_IN:
            raise PermissionDenied
        if changes and office.status != Office.Status.APPROVED:
            raise PermissionDenied
        request.office = office
        return view(request, *args, **kwargs)

    return wrapper


class LoginView(auth_views.LoginView):
    form_class = OfficeLoginForm
    template_name = "office/login.html"
    redirect_authenticated_user = False  # the owner may be logged in to the admin
    next_page = reverse_lazy("office:home")


class LogoutView(auth_views.LogoutView):
    next_page = reverse_lazy("office:login")


@office_required
def home(request):
    """Upcoming bookings first, then cars (EXPERIENCE.md). Bookings arrive in epic 3."""
    cars = request.office.cars.all()  # only this office's cars (AD-4)
    return render(request, "office/home.html", {"office": request.office, "cars": cars})



@office_required
def cars(request):
    """The office's cars, with "Add a car" (EXPERIENCE.md)."""
    return render(request, "office/cars.html", {"office": request.office, "cars": request.office.cars.all()})


@office_required(changes=True)
def car_add(request):
    form = CarForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        car = form.save(commit=False)
        car.office = request.office  # never from the form (AD-4)
        car.save()
        messages.success(request, "Car saved.")
        return redirect("office:car_edit", car.pk)
    return render(request, "office/car_form.html", {"office": request.office, "form": form})


@office_required
def car_edit(request, car_id):
    """Edit one of this office's cars; removed cars, or a paused office, see it read-only."""
    car = get_object_or_404(Car, pk=car_id, office=request.office)  # another office's car: 404
    read_only = car.status == Car.Status.REMOVED or request.office.status != Office.Status.APPROVED
    if request.method == "POST":
        if read_only:
            raise PermissionDenied
        form = CarForm(request.POST, instance=car)
        if form.is_valid():
            form.save()
            messages.success(request, "Car saved.")
            return redirect("office:car_edit", car.pk)
    else:
        form = CarForm(instance=car)
    return render(request, "office/car_form.html",
                  {"office": request.office, "form": form, "car": car, "read_only": read_only})
