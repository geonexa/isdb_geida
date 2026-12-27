"""
Users in the administration: one role per person instead of Django's separate switches, and actions to change
roles, activate, deactivate and send a password reset link.

Only administrators (superusers) change roles or touch other staff accounts, and nobody changes their own role or
deactivates themselves, so there is always at least one administrator left.
"""
import logging
import secrets

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth.models import Group
from django.contrib.auth.tokens import default_token_generator
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Q
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.translation import ngettext

from apps.core.admin_site import menu_name
from apps.core.admin_ui import ReadOnlyAdmin, pill
from apps.projects.access import REVIEWER_GROUP

from . import emails, otp
from .forms import ResetRequestForm
from .models import AllowedDomain

log = logging.getLogger(__name__)
User = get_user_model()
ROLES = [
    ("user", "User"),
    ("reviewer", "Reviewer"),
    ("staff", "Staff (permissions set below)"),
    ("admin", "Administrator"),
]
ROLE_HELP = ("User: own projects and published ones. Reviewer: sees, "
             "edits and publishes every project. Staff: a reviewer who can also open this administration, limited to "
             "the permissions below. Administrator: everything.")


def role_of(user):
    if user.is_superuser:
        return "admin"
    if user.is_staff:
        return "staff"
    names = {g.name for g in user.groups.all()}
    return "reviewer" if REVIEWER_GROUP in names else "user"


def set_role(user, role):
    user.is_superuser = role == "admin"
    user.is_staff = role in ("admin", "staff")
    user.save(update_fields=["is_superuser", "is_staff"])
    group = Group.objects.get_or_create(name=REVIEWER_GROUP)[0]
    if role == "reviewer":
        user.groups.add(group)
    else:
        user.groups.remove(group)


def email_taken(email, pk=None):
    return User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exclude(pk=pk).exists()


def reset_base(request):
    base = settings.FRONTEND_URL or request.build_absolute_uri("/").rstrip("/")
    return f"{base}/accounts/password-reset"


class AddUserForm(forms.ModelForm):
    """An account made by an administrator, with an email of any domain: active at once. The person gets a link to
    choose their own password."""
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if email_taken(email):
            raise forms.ValidationError("An account with this email already exists.")
        self.instance.username = email
        return email

    def save(self, commit=True):
        # A password nobody knows, not an "unusable" one: Django sends no reset link to accounts without a password,
        # and the person needs one when the invitation has expired.
        self.instance.set_password(secrets.token_urlsafe(32))
        return super().save(commit)


class ChangeUserForm(UserChangeForm):
    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if email and email_taken(email, self.instance.pk):
            raise forms.ValidationError("Another account uses this email.")
        return email

    def save(self, commit=True):
        # Accounts sign in with their email: keep the username the same when it was the email.
        if "email" in self.changed_data and "username" not in self.changed_data and self.cleaned_data.get("email"):
            if self.instance.username.lower() == (self.initial.get("email") or "").lower():
                self.instance.username = self.cleaned_data["email"]
        return super().save(commit)


class ChangeUserAndRoleForm(ChangeUserForm):
    role = forms.ChoiceField(choices=ROLES, help_text=ROLE_HELP)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["role"] = self.fields["role"].initial = role_of(self.instance)


class RoleFilter(admin.SimpleListFilter):
    title = "role"
    parameter_name = "role"

    def lookups(self, request, model_admin):
        return [(value, label.split(" (")[0]) for value, label in ROLES]

    def queryset(self, request, qs):
        reviewer = Q(groups__name=REVIEWER_GROUP)
        plain = qs.filter(is_staff=False, is_superuser=False)
        return {
            "admin": lambda: qs.filter(is_superuser=True),
            "staff": lambda: qs.filter(is_staff=True, is_superuser=False),
            "reviewer": lambda: plain.filter(reviewer),
            "user": lambda: plain.exclude(pk__in=User.objects.filter(reviewer)),
        }.get(self.value(), lambda: qs)()


class StateFilter(admin.SimpleListFilter):
    title = "status"
    parameter_name = "state"

    def lookups(self, request, model_admin):
        return [("active", "Active"), ("unverified", "Not signed in yet, inactive"), ("off", "Inactive")]

    def queryset(self, request, qs):
        return {
            "active": lambda: qs.filter(is_active=True),
            "unverified": lambda: qs.filter(is_active=False, last_login=None),
            "off": lambda: qs.filter(is_active=False),
        }.get(self.value(), lambda: qs)()


admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(Group)
class GeidaGroupAdmin(GroupAdmin):
    list_display = ("name", "people")

    @admin.display(description="users")
    def people(self, obj):
        return obj.user_set.count()


@admin.register(User)
class GeidaUserAdmin(UserAdmin):
    form = ChangeUserForm
    add_form = AddUserForm
    list_display = ("person", "email", "role_label", "state", "date_joined", "last_login")
    list_filter = (StateFilter, RoleFilter, "date_joined")
    list_per_page = 50
    ordering = ("-date_joined",)
    date_hierarchy = None
    readonly_fields = ("last_login", "date_joined")
    actions = ["make_user", "make_reviewer", "make_admin", "activate", "deactivate", "send_reset"]
    add_fieldsets = ((None, {"fields": ("email", "first_name", "last_name"),
                             "description": "You can add any email here, also of organisations that can't register themselves. "
                                            "GEIDA emails them a link to choose their password. The account is active at "
                                            "once; set its role on the next page."}),)
    ACCOUNT = ("Account", {"fields": ("first_name", "last_name", "email", "username", "password")})
    DATES = ("Dates", {"fields": ("last_login", "date_joined")})
    ADVANCED = ("Permissions for Staff, and other groups", {
        "classes": ("collapse",), "fields": ("groups", "user_permissions"),
        "description": "Only needed for the Staff role: choose the tables they can open and change."})

    # Columns ---------------------------------------------------------------------------------------------
    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("groups")

    @admin.display(description="name", ordering="first_name")
    def person(self, obj):
        return obj.get_full_name() or obj.get_username()

    @admin.display(description="role")
    def role_label(self, obj):
        role = role_of(obj)
        return pill("active" if role == "admin" else "", dict(ROLES)[role].split(" (")[0])

    @admin.display(description="status", ordering="is_active")
    def state(self, obj):
        if obj.is_active:
            return pill("active", "Active")
        return pill("unverified", "Not verified") if otp.is_unverified(obj) else pill("deactivated", "Deactivated")

    # Who may change whom ---------------------------------------------------------------------------------
    @staticmethod
    def _allowed(request, obj):
        return obj is None or request.user.is_superuser or not (obj.is_staff or obj.is_superuser)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and self._allowed(request, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and self._allowed(request, obj) and obj != request.user

    def _sets_role(self, request, obj):
        return request.user.is_superuser and obj != request.user

    def get_form(self, request, obj=None, **kwargs):
        if obj is not None and self._sets_role(request, obj):
            kwargs["form"] = ChangeUserAndRoleForm
        return super().get_form(request, obj, **kwargs)

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return self.add_fieldsets
        if self._sets_role(request, obj):
            return (self.ACCOUNT, ("Access", {"fields": ("role", "is_active")}), self.DATES, self.ADVANCED)
        return (self.ACCOUNT, ("Access", {"fields": ("role_label", "is_active")}), self.DATES)

    def get_readonly_fields(self, request, obj=None):
        fields = self.readonly_fields
        if obj is not None and not self._sets_role(request, obj):
            fields += ("role_label",)
        if obj == request.user:
            fields += ("is_active",)
        return fields

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            transaction.on_commit(lambda: self._invite(request, obj))

    def _invite(self, request, user):
        context = {"user": user, "reset_base": reset_base(request), "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                   "token": default_token_generator.make_token(user)}
        try:
            emails.send("invitation", "Your GEIDA account", context, user.email)
        except Exception:  # noqa: BLE001
            log.exception("Couldn't send the invitation to user %s", user.pk)
            self.message_user(request, "The account was created, but the invitation email could not be sent. Try the action "
                              "“Send a password reset link” in the list of users later.", messages.WARNING)
        else:
            self.message_user(request, f"Invitation sent to {user.email}.", messages.SUCCESS)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        if change and "role" in form.changed_data:
            set_role(form.instance, form.cleaned_data["role"])

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)     # deactivate people instead; one account can still be deleted on its page
        if not request.user.is_superuser:
            for name in ("make_user", "make_reviewer", "make_admin"):
                actions.pop(name, None)
        return actions

    # Actions ---------------------------------------------------------------------------------------------
    def _each(self, request, queryset, change, done, note):
        """Run change(user) on every selected user this person may change, and record it."""
        count = skipped = 0
        for user in queryset:
            if user == request.user or not self.has_change_permission(request, user) or change(user) is False:
                skipped += 1
                continue
            self.log_change(request, user, note)
            count += 1
        if count:
            self.message_user(request, ngettext("%d user: ", "%d users: ", count) % count + done, messages.SUCCESS)
        if skipped:
            self.message_user(request, ngettext("%d user was skipped", "%d users were skipped", skipped) % skipped
                              + " (your own account, no change needed, or not allowed).", messages.WARNING)

    def _role(self, request, queryset, role):
        def change(user):
            if role_of(user) == role:
                return False
            set_role(user, role)
        label = dict(ROLES)[role]
        self._each(request, queryset, change, f"role changed to {label}.", f"Role changed to {label}.")

    @admin.action(description="Set role: User", permissions=["change"])
    def make_user(self, request, queryset):
        self._role(request, queryset, "user")

    @admin.action(description="Set role: Reviewer", permissions=["change"])
    def make_reviewer(self, request, queryset):
        self._role(request, queryset, "reviewer")

    @admin.action(description="Set role: Administrator", permissions=["change"])
    def make_admin(self, request, queryset):
        self._role(request, queryset, "admin")

    def _active(self, request, queryset, active):
        def change(user):
            if user.is_active == active:
                return False
            user.is_active = active
            user.save(update_fields=["is_active"])
        # otp.is_unverified looks for "activ" in this note.
        word = "Activated" if active else "Deactivated"
        self._each(request, queryset, change, f"{word.lower()}.", f"{word}.")

    @admin.action(description="Activate (also without a verified email)", permissions=["change"])
    def activate(self, request, queryset):
        self._active(request, queryset, True)

    @admin.action(description="Deactivate", permissions=["change"])
    def deactivate(self, request, queryset):
        self._active(request, queryset, False)

    @admin.action(description="Send a password reset link", permissions=["change"])
    def send_reset(self, request, queryset):
        def change(user):
            form = ResetRequestForm(data={"email": user.email})
            if not user.is_active or not form.is_valid() or not list(form.get_users(user.email)):
                return False
            form.save(request=request, use_https=request.is_secure(),
                      extra_email_context={"reset_base": reset_base(request)})
        self._each(request, queryset, change, "password reset link requested. If an email doesn't arrive, check the mail "
                   "settings in the server log.", "Password reset link sent.")


@admin.register(AllowedDomain)
class AllowedDomainAdmin(admin.ModelAdmin):
    list_display = ("domain", "organisation", "created")
    search_fields = ("domain", "organisation")
    fieldsets = ((None, {"fields": ("domain", "organisation"),
                         "description": "Everyone with an email of this organisation can create a GEIDA account. To let in one "
                                        "person only, add them under Users. Removing a domain stops new accounts; existing "
                                        "ones keep working until you deactivate them."}),)


class ActionFilter(admin.SimpleListFilter):
    title = "action"
    parameter_name = "did"

    def lookups(self, request, model_admin):
        return [("1", "Added"), ("2", "Changed"), ("3", "Deleted")]

    def queryset(self, request, qs):
        return qs.filter(action_flag=self.value()) if self.value() in ("1", "2", "3") else qs


class TableFilter(admin.SimpleListFilter):
    """Only the tables that appear in the log, by the names of the menu."""
    title = "table"
    parameter_name = "table"

    def lookups(self, request, model_admin):
        used = ContentType.objects.filter(pk__in=LogEntry.objects.order_by().values("content_type"))
        return sorted(((str(t.pk), menu_name(t.model_class())) for t in used if t.model_class()), key=lambda x: x[1])

    def queryset(self, request, qs):
        return qs.filter(content_type=self.value()) if (self.value() or "").isdigit() else qs


@admin.register(LogEntry)
class LogEntryAdmin(ReadOnlyAdmin):
    list_display = ("when", "user", "what", "table", "item", "note")
    list_filter = (ActionFilter, TableFilter)
    search_fields = ("object_repr", "change_message", "user__username", "user__email")
    date_hierarchy = "action_time"
    list_select_related = ("user", "content_type")
    fields = ("when", "user", "what", "table", "item", "note")
    readonly_fields = fields

    def has_delete_permission(self, request, obj=None):
        return False    # the record of who changed what stays complete

    @admin.display(description="time", ordering="action_time")
    def when(self, obj):
        return obj.action_time

    @admin.display(description="table", ordering="content_type")
    def table(self, obj):
        model = obj.content_type and obj.content_type.model_class()
        return menu_name(model) if model else "-"

    @admin.display(description="item", ordering="object_repr")
    def item(self, obj):
        return obj.object_repr

    @admin.display(description="action", ordering="action_flag")
    def what(self, obj):
        return pill({1: "done", 3: "failed"}.get(obj.action_flag, ""), {1: "Added", 2: "Changed", 3: "Deleted"}[obj.action_flag])

    @admin.display(description="details")
    def note(self, obj):
        return obj.get_change_message() or "-"
