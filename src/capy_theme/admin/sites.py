"""Site themes in the admin: a different theme for particular domains.

One install can serve several domains. A site theme makes that domain use its own
theme; every other domain uses the theme activated for every site. Needs the
publish_theme permission, like activating.
"""

from django import forms
from django.contrib import admin

from ..models import SiteTheme, Theme, ThemeAssignment
from .publish_permission import PublishPermissionMixin


class SiteThemeForm(forms.ModelForm):
    class Meta:
        model = SiteTheme
        fields = ["site", "theme"]
        labels = {"site": "Domain"}
        help_texts = {
            "site": "e.g. shop.example.com or localhost (no https://, path or port). "
            "It must also be in the project's ALLOWED_HOSTS.",
        }

    def clean_site(self):
        site = self.cleaned_data["site"].strip().lower()
        if not site:
            raise forms.ValidationError(
                "Give a domain. For every site, use Activate on the theme list."
            )
        return site

    def clean(self):
        # `scheme` follows the theme and isn't on the form, so Django skips the
        # (site, scheme) unique-constraint check. Validate it here, so a second
        # default for the same domain and scheme is a clear error, not a 500 (#307).
        cleaned = super().clean()
        theme = cleaned.get("theme")
        site = cleaned.get("site")
        if theme is not None and theme.scheme is None:
            raise forms.ValidationError(
                {"theme": "That theme's base no longer exists in daisyUI; choose another."}
            )
        if theme is not None and site:
            clash = (
                ThemeAssignment.objects.filter(
                    site=site, scheme=theme.scheme, starts_at__isnull=True, ends_at__isnull=True
                )
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if clash:
                raise forms.ValidationError(
                    f"{site} already has a default {theme.scheme} theme. "
                    "Change or remove that one first."
                )
        return cleaned


@admin.register(SiteTheme)
class SiteThemeAdmin(PublishPermissionMixin, admin.ModelAdmin):
    form = SiteThemeForm
    list_display = ["site", "theme"]
    list_select_related = ["theme"]
    ordering = ["site"]
    search_fields = ["site"]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .exclude(site="")
            .filter(starts_at__isnull=True, ends_at__isnull=True)
        )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "theme":
            kwargs["queryset"] = Theme.objects.filter(live_revision__isnull=False)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
