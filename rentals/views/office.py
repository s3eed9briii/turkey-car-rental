"""Office pages at /office/. Apply, login and set-password are public; the rest use @office_required."""
from functools import partial, wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.models import User
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone

from .. import booking, offices, photos
from ..forms import DUPLICATE_EMAIL, BlockForm, CarForm, OfficeApplyForm, OfficeLoginForm, OfficeSetPasswordForm
from ..models import Block, Car, CarPhoto, Office, Reservation


def apply(request):
    """An office signs up and lands on its own home page, logged in (R1, R4)."""
    # Bind on every POST, even an empty one, so a blank submit shows its errors.
    form = OfficeApplyForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        try:
            office = offices.sign_up(form)
        except IntegrityError:
            # Two applications with the same email at the same moment: the second loses.
            # Any other integrity error is a real bug, so let it through.
            email = form.cleaned_data["email"]
            if not (Office.objects.filter(email__iexact=email).exists()
                    or User.objects.filter(username__iexact=email).exists()):
                raise
            form.add_error("email", DUPLICATE_EMAIL)
        else:
            login(request, office.user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, "Welcome to Rota! Add your first car to start getting bookings.")
            return redirect("office:home")
    from .tourist import district_picker_data
    return render(request, "office/apply.html", {"form": form, "district_picker": district_picker_data(for_office=True)})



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


def _bookings(office):
    """This office's bookings only (AD-4), read from their snapshot (AD-8)."""
    return Reservation.objects.filter(car__office=office)


def _upcoming(office):
    """Not yet returned, soonest first."""
    return _bookings(office).filter(return_date__gte=timezone.localdate()).order_by("pickup_date", "id")


HOME_BOOKINGS = 10


@office_required
def home(request):
    """Upcoming bookings first, then cars (EXPERIENCE.md)."""
    # Home: only bookings still going ahead; the bookings page also shows cancelled ones.
    upcoming = list(_upcoming(request.office).filter(status=Reservation.Status.CONFIRMED)[:HOME_BOOKINGS + 1])
    return render(request, "office/home.html", {
        "office": request.office,
        "bookings": upcoming[:HOME_BOOKINGS],
        "more_bookings": len(upcoming) > HOME_BOOKINGS,
        "cars": request.office.cars.all(),  # only this office's cars (AD-4)
    })


@office_required
def bookings(request):
    """All of this office's bookings: upcoming first, then past ones, newest first (R18)."""
    today = timezone.localdate()
    return render(request, "office/bookings.html", {
        "office": request.office,
        "upcoming": _upcoming(request.office),
        "past": _bookings(request.office).filter(return_date__lt=today).order_by("-pickup_date", "-id"),
    })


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
    car = _own_car(request, car_id)
    read_only = car.read_only_reason
    if request.method == "POST":
        if read_only:
            raise PermissionDenied
        form = CarForm(request.POST, instance=car)
        if form.is_valid():
            try:
                offices.save_car_edit(car, form)
            except offices.OfficeError:
                raise PermissionDenied from None  # removed or paused while the form was open
            messages.success(request, "Car saved.")
            return redirect("office:car_edit", car.pk)
    else:
        form = CarForm(instance=car)
    return render(request, "office/car_form.html", {
        "office": request.office, "form": form, "car": car, "read_only": read_only,
        "photos": car.photos.all(), "max_photos": photos.MAX_PHOTOS,
    })


def _own_car(request, car_id):
    """One of this office's cars; another office's car gives 404 (AD-4)."""
    return get_object_or_404(Car.objects.select_related("office"), pk=car_id, office=request.office)


def _active_car(request, car_id):
    """One of this office's cars that it may still change (Car.can_change), else 403."""
    car = _own_car(request, car_id)
    if not car.can_change:
        raise PermissionDenied
    return car


def _to_photos(car_id):
    """Back to the photos part of the car's edit page."""
    return redirect(f"{reverse('office:car_edit', args=[car_id])}#photos")


@office_required(changes=True)
def photo_add(request, car_id):
    """Add one or more photos from the car's edit page (R5)."""
    car = _active_car(request, car_id)
    if request.method != "POST":
        return redirect("office:car_edit", car.pk)
    uploads = request.FILES.getlist("photos")
    room = photos.room_left(car)
    if not uploads:
        messages.error(request, "Choose a photo first.")
    elif len(uploads) > room:
        # Never decode more files than can be kept.
        skipped = uploads[room:]
        uploads = uploads[:room]
        messages.error(request, f"{photos.TOO_MANY} Not added: {', '.join(u.name for u in skipped)}.")
    saved = 0
    for upload in uploads:
        try:
            photos.save_photo(car, upload)
            saved += 1
        except photos.PhotoError as error:
            messages.error(request, f"{upload.name}: {error}")
    if saved:
        messages.success(request, f"Photo{'s' if saved > 1 else ''} added.")
    return _to_photos(car.pk)


def _photo(request, car_id, photo_id):
    car = _active_car(request, car_id)
    return get_object_or_404(CarPhoto, pk=photo_id, car=car)


@office_required(changes=True)
def photo_remove(request, car_id, photo_id):
    photo = _photo(request, car_id, photo_id)
    if request.method == "POST":
        photos.remove_photo(photo)
        messages.success(request, "Photo removed.")
    return _to_photos(car_id)


@office_required(changes=True)
def photo_first(request, car_id, photo_id):
    photo = _photo(request, car_id, photo_id)
    if request.method == "POST":
        photos.make_first(photo)
        messages.success(request, "Photo moved first.")
    return _to_photos(car_id)


@office_required(changes=True)
def car_remove(request, car_id):
    """"Remove this car", with a confirm step (EXPERIENCE.md)."""
    car = _active_car(request, car_id)
    if request.method == "POST":
        try:
            offices.remove_car(car, by=Car.RemovedBy.OFFICE)
        except offices.OfficeError as error:
            messages.error(request, str(error))
            return redirect("office:car_edit", car.pk)
        messages.success(request, f"{car.name} is removed.")
        return redirect("office:cars")
    return render(request, "office/car_remove.html", {"office": request.office, "car": car})


@office_required
def car_blocks(request, car_id):
    """A car's blocked dates: list, add (R8). Read-only for a removed car or paused office."""
    car = _own_car(request, car_id)
    can_change = car.can_change
    form = BlockForm(request.POST if request.method == "POST" else None)
    if form.is_bound:
        if not can_change:
            raise PermissionDenied
        if form.is_valid():
            try:
                booking.add_block(car, form.cleaned_data["first_day"], form.cleaned_data["last_day"])
            except booking.BookingUnavailable as error:
                form.add_error(None, str(error))
            else:
                messages.success(request, "Dates blocked.")
                return redirect("office:car_blocks", car.pk)
    blocks = car.blocks.filter(last_day__gte=timezone.localdate())
    return render(request, "office/car_blocks.html", {
        "office": request.office, "car": car, "form": form, "blocks": blocks, "can_change": can_change,
    })


@office_required(changes=True)
def block_remove(request, car_id, block_id):
    """Remove a block, with a confirm step (EXPERIENCE.md)."""
    car = _active_car(request, car_id)
    block = get_object_or_404(Block, pk=block_id, car=car)
    if request.method == "POST":
        try:
            booking.remove_block(block)
        except booking.BookingUnavailable:
            raise PermissionDenied from None
        messages.success(request, "Block removed.")
        return redirect("office:car_blocks", car.pk)
    return render(request, "office/block_remove.html", {"office": request.office, "car": car, "block": block})
