"""Office pages at /office/. Apply is public; the rest arrive with login (story 5)."""
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render

from ..forms import DUPLICATE_EMAIL, OfficeApplyForm
from ..models import Office


def apply(request):
    """An office applies (R1); post-redirect-get to the thanks page."""
    # Bind on every POST, even an empty one, so a blank submit shows its errors.
    form = OfficeApplyForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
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
