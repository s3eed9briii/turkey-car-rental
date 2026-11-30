from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.models import User
from django.utils import timezone

from .districts import DISTRICTS
from .models import USERNAME_MAX, Car, Office


class DateInput(forms.DateInput):
    """A native date picker (the phone's own calendar opens)."""

    input_type = "date"


class FirstErrorMixin:
    """Tells the template which field gets keyboard focus after a failed submit."""

    # The fields that can take focus, in page order. None means every field.
    focus_fields = None

    @property
    def first_error_field(self):
        """Name of the first focusable field with an error, or None."""
        for name in self.focus_fields or self.fields:
            if name in self.errors:
                return name
        return None


class SearchForm(FirstErrorMixin, forms.Form):
    """District and dates for a search in Istanbul (R9). Used by Search and the car list."""

    # The district select has its own error line but no autofocus; focus goes to the dates.
    focus_fields = ("pickup_date", "return_date")

    district = forms.ChoiceField(
        label="Pick up in",
        choices=[("", "All of Istanbul")] + DISTRICTS,
        required=False,  # empty: every district
        error_messages={"invalid_choice": "Please choose a district from the list"},
    )
    # "invalid" covers a date that isn't a real date, e.g. 2026-13-40.
    pickup_date = forms.DateField(
        label="Pickup date",
        widget=DateInput(),
        error_messages={
            "required": "Please pick a pickup date",
            "invalid": "Please pick a pickup date",
        },
    )
    return_date = forms.DateField(
        label="Return date",
        widget=DateInput(),
        error_messages={
            "required": "Please pick a return date",
            "invalid": "Please pick a return date",
        },
    )

    # The query keys this form reads; any other key (e.g. utm_source) is ignored.
    # Optional: only cars of this brand (the first word of the car's name, e.g. "Toyota").
    brand = forms.CharField(required=False, max_length=30)

    KEYS = ("district", "brand", "pickup_date", "return_date")

    def clean_pickup_date(self):
        pickup_date = self.cleaned_data["pickup_date"]
        # localdate() is today in Istanbul, because TIME_ZONE is Europe/Istanbul.
        if pickup_date < timezone.localdate():
            raise forms.ValidationError("Please pick a pickup date from today onwards")
        return pickup_date

    def clean(self):
        cleaned = super().clean()
        pickup_date = cleaned.get("pickup_date")
        return_date = cleaned.get("return_date")
        # Only compare when both dates are valid on their own.
        if pickup_date and return_date and return_date <= pickup_date:
            self.add_error("return_date", "Please pick a return date after the pickup date")
        return cleaned


class ReservationForm(FirstErrorMixin, forms.Form):
    """Name and email on the booking form (R8)."""

    # CharField strips spaces first, so a name of only spaces fails "required".
    name = forms.CharField(
        label="Name",
        max_length=100,
        error_messages={"required": "Please enter your name"},
    )
    email = forms.EmailField(
        label="Email",
        error_messages={
            "required": "Please enter a valid email",
            "invalid": "Please enter a valid email",
        },
    )
    # The total the page showed (AD-8); a missing or edited value counts as a changed price.
    shown_total_try = forms.IntegerField(required=False, widget=forms.HiddenInput)


class DetailsForm(FirstErrorMixin, forms.Form):
    """The tourist's name and email, kept on this phone to fill in the booking form."""

    name = ReservationForm.base_fields["name"]
    email = ReservationForm.base_fields["email"]


DUPLICATE_EMAIL = "An account with this email already exists. Log in instead."


class OfficeApplyForm(FirstErrorMixin, forms.ModelForm):
    """An office signs up with its business details and a password, and can start at once
    (Saeed's decision, 2026-11-29: no approval step; the owner can still pause an office)."""

    password1 = forms.CharField(
        label="Password", strip=False, widget=forms.PasswordInput,
        error_messages={"required": "Please choose a password"},
    )
    password2 = forms.CharField(
        label="Repeat the password", strip=False, widget=forms.PasswordInput,
        error_messages={"required": "Please repeat the password"},
    )

    class Meta:
        model = Office
        fields = ["name", "address", "district", "phone", "email", "permit_number"]
        labels = {"name": "Business name", "permit_number": "Rental permit number"}
        error_messages = {
            "name": {"required": "Please enter your business name"},
            "address": {"required": "Please enter your address"},
            "district": {"required": "Please choose your district",
                         "invalid_choice": "Please choose your district"},
            "phone": {"required": "Please enter a phone number"},
            "email": {
                "required": "Please enter a valid email",
                "invalid": "Please enter a valid email",
            },
            "permit_number": {"required": "Please enter your rental permit number"},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["district"].required = True
        self.fields["district"].choices = [("", "Choose your district")] + DISTRICTS

    def clean_email(self):
        # One login per email, whatever its case (AD-5), so store it lower-cased.
        email = self.cleaned_data["email"].lower()
        if len(email) > USERNAME_MAX:  # it becomes the office's login (AD-5)
            raise forms.ValidationError(f"Please use an email of at most {USERNAME_MAX} characters")
        if Office.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError(DUPLICATE_EMAIL)
        return email

    def clean(self):
        cleaned = super().clean()
        password1, password2 = cleaned.get("password1"), cleaned.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error("password2", "The two passwords are not the same")
        elif password1:
            # Django's rules: long enough, not common, not only numbers, not like the email.
            would_be = User(username=cleaned.get("email", ""), email=cleaned.get("email", ""))
            try:
                password_validation.validate_password(password1, would_be)
            except forms.ValidationError as error:
                self.add_error("password1", error)
        return cleaned


class OfficeSetPasswordForm(FirstErrorMixin, SetPasswordForm):
    """"Choose your password" from the approval email (AD-5)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = "New password"
        self.fields["new_password2"].label = "Repeat the password"


NOT_APPROVED = "Your office is not approved yet."


class OfficeLoginForm(FirstErrorMixin, AuthenticationForm):
    """Office login with email and password (R4). Only approved or suspended offices get in."""

    error_messages = {
        "invalid_login": "Please enter the email and password of your office account.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email"
        self.fields["password"].label = "Password"

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()  # logins are lower-cased (AD-5)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        office = getattr(user, "office", None)
        if office is None:
            # The owner or any other non-office account: same message as a wrong password.
            raise forms.ValidationError(self.error_messages["invalid_login"], code="invalid_login")
        if office.status not in office.CAN_LOG_IN:
            raise forms.ValidationError(NOT_APPROVED, code="not_approved")


class CarForm(FirstErrorMixin, forms.ModelForm):
    """An office's car: details, daily price and the four terms (R5, R6)."""

    transmission = forms.ChoiceField(
        label="Transmission",
        choices=[("Automatic", "Automatic"), ("Manual", "Manual")],
        error_messages={"required": "Please choose a transmission",
                        "invalid_choice": "Please choose a transmission"},
    )
    seats = forms.IntegerField(
        label="Seats", min_value=1, max_value=9,
        error_messages={"required": "Please enter the number of seats",
                        "invalid": "Please enter the number of seats",
                        "min_value": "Please enter 1 to 9 seats", "max_value": "Please enter 1 to 9 seats"},
    )
    daily_rate_try = forms.IntegerField(
        label="Daily price (TRY)", min_value=1, max_value=1_000_000,
        error_messages={"required": "Please enter the daily price in TRY",
                        "invalid": "Please enter the daily price as a whole number of TRY",
                        "min_value": "Please enter a price above 0", "max_value": "Please enter a smaller price"},
    )
    deposit_try = forms.IntegerField(
        label="Deposit (TRY)", min_value=0, max_value=10_000_000,
        error_messages={"required": "Please enter the deposit in TRY (0 for none)",
                        "invalid": "Please enter the deposit as a whole number of TRY",
                        "min_value": "Please enter 0 or more", "max_value": "Please enter a smaller deposit"},
    )

    class Meta:
        model = Car
        fields = ["name", "transmission", "seats", "daily_rate_try", "deposit_try",
                  "fuel_policy", "mileage_limit", "included"]
        labels = {"name": "Car name", "fuel_policy": "Fuel policy", "mileage_limit": "Mileage limit",
                  "included": "What's included"}
        error_messages = {
            "name": {"required": "Please enter the car's name, e.g. Toyota Corolla"},
            "fuel_policy": {"required": "Please enter the fuel policy, e.g. Full-to-full"},
            "mileage_limit": {"required": "Please enter the mileage limit, e.g. Unlimited"},
            "included": {"required": "Please say what's included, e.g. Basic insurance"},
        }


class BlockForm(FirstErrorMixin, forms.Form):
    """First and last day an office closes a car (R8)."""

    first_day = forms.DateField(
        label="First day", widget=DateInput(),
        error_messages={"required": "Please pick a first day", "invalid": "Please pick a first day"},
    )
    last_day = forms.DateField(
        label="Last day", widget=DateInput(),
        error_messages={"required": "Please pick a last day", "invalid": "Please pick a last day"},
    )

    def clean_first_day(self):
        first_day = self.cleaned_data["first_day"]
        if first_day < timezone.localdate():
            raise forms.ValidationError("Please pick a first day from today onwards")
        return first_day

    def clean(self):
        cleaned = super().clean()
        first_day, last_day = cleaned.get("first_day"), cleaned.get("last_day")
        if first_day and last_day and last_day < first_day:
            self.add_error("last_day", "Please pick a last day on or after the first day")
        return cleaned
