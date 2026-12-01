"""The site-theme admin form validates the (site, scheme) default clash itself, so a
duplicate is a clear form error instead of a database 500 (#307)."""

import pytest

from capy_theme.admin.sites import SiteThemeForm
from capy_theme.models import Theme, ThemeAssignment
from capy_theme.themes.publishing import publish

pytestmark = pytest.mark.django_db


def published(name, base="light"):
    theme = Theme.objects.create(name=name, slug=name.lower(), base=base)
    publish(theme)
    return theme


def test_a_second_default_for_the_same_domain_and_scheme_is_a_form_error():
    ThemeAssignment.objects.create(theme=published("L1"), site="shop.example.com")
    other = published("L2")
    form = SiteThemeForm(data={"site": "shop.example.com", "theme": other.pk})
    assert not form.is_valid()
    assert "already has a default light theme" in " ".join(form.non_field_errors())


def test_a_default_for_the_other_scheme_on_the_same_domain_is_allowed():
    ThemeAssignment.objects.create(theme=published("Light"), site="shop.example.com")
    dark = published("Dark", base="night")
    form = SiteThemeForm(data={"site": "shop.example.com", "theme": dark.pk})
    assert form.is_valid(), form.errors


def test_a_theme_whose_base_was_removed_is_a_form_error():
    theme = published("Gone")
    Theme.objects.filter(pk=theme.pk).update(base="not-a-real-daisyui-base")
    form = SiteThemeForm(data={"site": "shop.example.com", "theme": theme.pk})
    assert not form.is_valid()
    assert "no longer exists" in " ".join(form.errors.get("theme", []))
