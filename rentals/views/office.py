"""Office pages at /office/. Apply is public; the rest arrive with login (story 5)."""
from django.contrib.auth import views as auth_views
from django.db import IntegrityError
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .. import offices
from ..forms import DUPLICATE_EMAIL, OfficeApplyForm, OfficeSetPasswordForm
from ..models import Office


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


def set_password_done(request):
    return render(request, "office/set_password_done.html")
