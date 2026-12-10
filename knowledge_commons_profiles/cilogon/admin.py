"""
Administrative views for CILogon.
"""

from typing import TYPE_CHECKING

from django import forms
from django.contrib import admin
from django.contrib import messages
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.db import IntegrityError
from django.db import transaction
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path
from django.urls import reverse

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.models import MaintenanceMode
from knowledge_commons_profiles.cilogon.models import ReservedUsername
from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.requesters import (
    provider_email_is_on_account,
)
from knowledge_commons_profiles.cilogon.requesters import requester_of
from knowledge_commons_profiles.cilogon.reserved_usernames import import_terms
from knowledge_commons_profiles.cilogon.reserved_usernames import (
    serialize_reserved_terms,
)
from knowledge_commons_profiles.cilogon.views import LoginLinkedElsewhereError
from knowledge_commons_profiles.cilogon.views import complete_verification

if TYPE_CHECKING:
    from knowledge_commons_profiles.newprofile.models import Profile


class ProfileChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj: Profile):
        return obj.admin_display()


@admin.register(SubAssociation)
class SubAssocationAdmin(admin.ModelAdmin):
    autocomplete_fields = ["profile"]
    search_fields = [
        "profile__username",
        "profile__email",
        "profile__name",
    ]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "profile":
            kwargs["form_class"] = ProfileChoiceField

        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    """
    Pending verifications. Verification emails do not always arrive, so an
    admin can complete one by hand: tick the rows, choose "Verify selected"
    and confirm. The result is the same as the person clicking their link,
    except that nobody is logged in; they simply log in as normal afterwards.
    """

    list_display = [
        "account",
        "request_kind",
        "login_or_email",
        "idp_name",
        "asked_by",
        "address_is_on_account",
        "created_at",
        "link_expired",
    ]
    list_filter = ["flow"]
    list_select_related = ["profile"]
    search_fields = [
        "profile__username",
        "profile__email",
        "profile__name",
        "sub",
    ]
    actions = ["verify_selected"]

    @admin.display(description="Account", ordering="profile__username")
    def account(self, obj):
        return obj.profile.admin_display() if obj.profile else "(no profile)"

    @admin.display(description="Kind of request", ordering="flow")
    def request_kind(self, obj):
        return obj.get_flow_display()

    @admin.display(description="Login ID or email", ordering="sub")
    def login_or_email(self, obj):
        return obj.sub

    @admin.display(description="Link expired", boolean=True)
    def link_expired(self, obj):
        return obj.is_expired()

    @admin.display(description="Asked by (says the login provider)")
    def asked_by(self, obj):
        requester = requester_of(obj)
        if requester is None:
            return "(not recorded)"
        return f"{requester.name} <{requester.email}>".strip()

    @admin.display(description="Is that address on the account?")
    def address_is_on_account(self, obj):
        # Deliberately words, not a tick. A login can be set up to claim
        # any address, so a match is no reason to approve; only a mismatch
        # tells the admin anything.
        matches = provider_email_is_on_account(requester_of(obj), obj.profile)
        if matches is None:
            return "(nothing to compare)"
        if matches:
            return "Yes, but unverified"
        return "NO: looks like somebody else's login"

    def _describe_for_approval(self, verification: EmailVerification):
        """
        Attach what an admin needs in order to judge a request: who the
        login provider says asked, whether that fits the account, and what
        the account already has.
        """
        is_login = verification.flow != EmailVerification.Flow.NEW_EMAIL
        profile = verification.profile

        verification.requester = requester_of(verification)
        verification.requester_matches = provider_email_is_on_account(
            verification.requester, profile
        )
        verification.existing_logins = (
            list(SubAssociation.objects.filter(profile=profile))
            if profile
            else []
        )
        # approving would be refused, and suggests two people are involved
        verification.linked_elsewhere = (
            is_login
            and SubAssociation.objects.filter(sub=verification.sub)
            .exclude(profile=profile)
            .exists()
        )
        return verification

    @admin.action(
        description="Verify selected (as if they had clicked the emailed link)",
        permissions=["change"],
    )
    def verify_selected(self, request, queryset):
        """
        Complete the selected verifications, after a confirmation page that
        spells out what each one will do.
        """
        verifications = list(queryset.select_related("profile"))

        if request.POST.get("confirm") != "yes":
            for verification in verifications:
                self._describe_for_approval(verification)

            context = {
                **self.admin_site.each_context(request),
                "title": "Verify without the emailed link",
                "opts": self.model._meta,
                "verifications": verifications,
                # Anybody can ask to link their login to somebody else's
                # account, so these need checking before they are approved.
                "has_login_link": any(
                    verification.flow == EmailVerification.Flow.LOGIN_LINK
                    for verification in verifications
                ),
                # The login's provider gives an address the account does
                # not hold: on the face of it, somebody else's login.
                "has_mismatch": any(
                    verification.requester_matches is False
                    for verification in verifications
                ),
                "action_checkbox_name": ACTION_CHECKBOX_NAME,
            }
            return TemplateResponse(
                request,
                "admin/cilogon/emailverification/verify_confirmation.html",
                context,
            )

        for verification in verifications:
            self._verify(request, verification)

        return None

    def _verify(self, request, verification: EmailVerification):
        label = str(verification)

        if verification.profile is None:
            messages.error(
                request, f"Could not verify {label}: it has no profile."
            )
            return

        try:
            # A savepoint, so one failure leaves the rest of the batch intact
            with transaction.atomic():
                self.log_change(
                    request,
                    verification,
                    f"Verified by hand without the emailed link "
                    f"({verification.get_flow_display()}).",
                )
                complete_verification(verification)
        except (IntegrityError, LoginLinkedElsewhereError):
            messages.error(
                request,
                f"Could not verify {label}: that login is already linked "
                f"to a different account.",
            )
            return

        messages.success(request, f"Verified {label}.")


@admin.register(MaintenanceMode)
class MaintenanceModeAdmin(admin.ModelAdmin):
    """Singleton: the one row is edited in place; it cannot be added to or
    deleted so the toggle and its message always have a stable home."""

    list_display = ["__str__", "enabled"]

    def has_add_permission(self, request):
        return not MaintenanceMode.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ReservedUsername)
class ReservedUsernameAdmin(admin.ModelAdmin):
    list_display = ["pattern", "active", "note"]
    list_filter = ["active"]
    list_editable = ["active"]
    search_fields = ["pattern", "note"]
    # Adds an "Import / export" button to the change list (see the template).
    change_list_template = "admin/cilogon/reservedusername/change_list.html"

    def get_urls(self):
        # Register the copy-and-paste import/export page alongside the standard
        # admin URLs for this model.
        urls = super().get_urls()
        custom = [
            path(
                "import-export/",
                self.admin_site.admin_view(self.import_export_view),
                name="cilogon_reservedusername_import_export",
            ),
        ]
        return custom + urls

    def import_export_view(self, request):
        """Export the current terms and import a pasted list."""
        if not self.has_change_permission(request):
            messages.error(request, "You do not have permission to do that.")
            return redirect(
                reverse("admin:cilogon_reservedusername_changelist")
            )

        if request.method == "POST":
            count = import_terms(request.POST.get("terms", ""))
            messages.success(
                request,
                f"Imported {count} reserved term(s). The list now contains "
                f"exactly what was pasted.",
            )
            return redirect(
                reverse("admin:cilogon_reservedusername_changelist")
            )

        # Export the currently active terms, ready to copy elsewhere.
        active_terms = ReservedUsername.objects.filter(
            active=True
        ).values_list("pattern", "note")
        context = {
            **self.admin_site.each_context(request),
            "title": "Import / export reserved usernames",
            "opts": self.model._meta,
            "export_text": serialize_reserved_terms(active_terms),
        }
        return TemplateResponse(
            request,
            "admin/cilogon/reservedusername/import_export.html",
            context,
        )
