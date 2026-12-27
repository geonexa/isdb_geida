import logging
import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.db import IntegrityError, transaction
from django.db.models import Q

from . import domains, emails, otp

log = logging.getLogger(__name__)
User = get_user_model()
# Names go into the emails GEIDA sends to an address nobody has verified yet: no links or markup.
NOT_A_NAME = re.compile(r"[<>/\\:@\[\]{}|\x00-\x1f]|www\.|\.(com|net|org|info|io)\b", re.I)


class StyledMixin:
    """Adds GEIDA input classes and sensible autocomplete hints."""

    def style_fields(self):
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "checkbox")
                continue
            widget.attrs.setdefault("class", "input")
            if self.errors.get(name):
                widget.attrs["aria-invalid"] = "true"


class SignInForm(StyledMixin, AuthenticationForm):
    remember = forms.BooleanField(label="Keep me signed in", required=False, initial=True)

    error_messages = {
        "invalid_login": "That email and password don't match an account. Check them and try again.",
        "inactive": "This account isn't verified yet.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email or username"
        self.fields["username"].widget.attrs.update({"autocomplete": "username", "autofocus": True, "placeholder": "name@isdb.org"})
        self.fields["password"].widget.attrs.update({"autocomplete": "current-password"})
        self.style_fields()


class RegisterForm(StyledMixin, UserCreationForm):
    first_name = forms.CharField(label="First name", max_length=60)
    last_name = forms.CharField(label="Last name", max_length=60)
    email = forms.EmailField(label="Work email")
    REGISTERED = "This email is already registered. Please sign in."
    accept = forms.BooleanField(label="I agree to use GEIDA data for IsDB project work", required=True)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].widget.attrs.update({"autocomplete": "given-name", "autofocus": True})
        self.fields["last_name"].widget.attrs.update({"autocomplete": "family-name"})
        self.fields["email"].widget.attrs.update({"autocomplete": "email", "placeholder": "name@isdb.org"})
        self.fields["password1"].label = "Password"
        self.fields["password1"].help_text = "At least 8 characters. Avoid common words and numbers only."
        self.fields["password2"].label = "Confirm password"
        self.fields["password2"].help_text = ""
        for f in ("password1", "password2"):
            self.fields[f].widget.attrs.update({"autocomplete": "new-password"})
        self.style_fields()

    def _clean_name(self, field):
        name = self.cleaned_data[field].strip()
        if NOT_A_NAME.search(name):
            raise forms.ValidationError("Enter a name without links or special characters.")
        return name

    def clean_first_name(self):
        return self._clean_name("first_name")

    def clean_last_name(self):
        return self._clean_name("last_name")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        user = User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).order_by("id").first()
        if (user is None or otp.is_unverified(user)) and not domains.may_register(email):
            raise forms.ValidationError(domains.NOT_ALLOWED, code="domain")
        if user and otp.is_unverified(user) and user.username == user.email == email:
            # Registered but never verified (a typo, a lost code, or someone else using this address):
            # registering again replaces it. Codes sent for the earlier password stop working.
            self.instance = user
        elif user:
            raise forms.ValidationError(self.REGISTERED, code="registered")
        return email

    def _post_clean(self):
        # Use the email as the username before Django validates the password.
        if self.cleaned_data.get("email"):
            self.instance.username = self.cleaned_data["email"]
        super()._post_clean()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.is_active = False  # activated after email verification
        if commit:
            with transaction.atomic():
                # Replacing an unverified registration: it may have been verified a moment ago.
                if user.pk and not otp.is_unverified(User.objects.select_for_update().get(pk=user.pk)):
                    raise IntegrityError("verified in the meantime")
                user.save()
        return user


class VerifyForm(forms.Form):
    code = forms.RegexField(regex=r"^\d{6}$", max_length=6, error_messages={"invalid": "Enter the 6-digit code from the email."})


class ResetRequestForm(StyledMixin, PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].label = "Work email"
        self.fields["email"].widget.attrs.update({"autocomplete": "email", "autofocus": True, "placeholder": "name@isdb.org"})
        self.style_fields()

    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email, **kwargs):
        """GEIDA's own email. A failure is logged, not raised: an error would reveal that the account exists."""
        try:
            emails.send("password_reset", "Reset your GEIDA password", context, to_email)
        except Exception:  # noqa: BLE001
            log.exception("Couldn't send the password reset email to user %s", context["user"].pk)


class NewPasswordForm(StyledMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = "New password"
        self.fields["new_password1"].help_text = "At least 8 characters. Avoid common words and numbers only."
        self.fields["new_password2"].label = "Confirm new password"
        for f in ("new_password1", "new_password2"):
            self.fields[f].widget.attrs.update({"autocomplete": "new-password"})
        self.fields["new_password1"].widget.attrs["autofocus"] = True
        self.style_fields()
