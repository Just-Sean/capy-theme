"""A theme is the default for its own scheme only: keeping assignments consistent
with the theme's scheme when the base changes, and the edges around it (#307)."""

import pytest
from django.core.cache import cache

from capy_theme.models import Theme, ThemeAssignment
from capy_theme.themes.active import UnknownBase, activate, default_theme
from capy_theme.themes.publishing import publish

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def empty_cache():
    cache.clear()
    yield
    cache.clear()


def published(name, base="light"):
    theme = Theme.objects.create(name=name, slug=name.lower(), base=base)
    publish(theme)
    return theme


def undated_defaults(theme):
    return ThemeAssignment.objects.filter(theme=theme, starts_at=None, ends_at=None)


def test_assignment_scheme_follows_the_theme_even_on_a_raw_create():
    # Bug D: scheme is set from the theme even when clean()/full_clean() is skipped.
    dark = published("Dark", base="dark")
    assignment = ThemeAssignment.objects.create(theme=dark, site="")
    assignment.refresh_from_db()
    assert assignment.scheme == "dark"


def test_changing_the_base_scheme_drops_the_stale_default_and_records_it():
    # Bug A: a light default whose theme becomes dark is dropped, not left serving
    # the wrong scheme, and what was dropped is recorded for the user.
    theme = published("Sunrise", base="light")
    activate(theme)
    assert default_theme("light") == theme

    theme.base = "night"  # dark
    theme.save()

    assert theme.defaults_dropped == (("", "light"),)
    assert default_theme("light") is None
    assert default_theme("dark") is None  # dropped, not moved — must re-activate
    assert not undated_defaults(theme).exists()


def test_reactivating_after_a_flip_leaves_a_single_default():
    theme = published("Sunrise", base="light")
    activate(theme)
    theme.base = "night"
    theme.save()

    activate(theme)  # now a dark theme

    assert default_theme("dark") == theme
    assert default_theme("light") is None
    assert list(undated_defaults(theme).values_list("scheme", flat=True)) == ["dark"]


def test_a_same_scheme_base_change_keeps_the_default():
    theme = published("Keep", base="light")
    activate(theme)

    theme.base = "cupcake"  # still light
    theme.save()

    assert theme.defaults_dropped == ()
    assert default_theme("light") == theme


def test_activate_never_leaves_a_theme_as_both_defaults():
    # Defensive: even starting from a stale other-scheme default (as pre-fix data
    # could be), activating ends with one default in the theme's current scheme.
    theme = published("Both", base="light")
    ThemeAssignment.objects.create(theme=theme, site="")  # light default
    Theme.objects.filter(pk=theme.pk).update(base="night")  # flip without the save() resync
    theme.refresh_from_db()

    activate(theme)  # theme is dark now

    assert set(undated_defaults(theme).values_list("scheme", flat=True)) == {"dark"}


def test_activating_a_theme_whose_base_was_removed_raises_unknown_base():
    # Bug C: no scheme (unknown base) is a clear error, not a NOT NULL 500.
    theme = published("Legacy", base="light")
    Theme.objects.filter(pk=theme.pk).update(base="not-a-real-daisyui-base")
    theme.refresh_from_db()
    assert theme.scheme is None

    with pytest.raises(UnknownBase):
        activate(theme)
    assert not ThemeAssignment.objects.filter(theme=theme).exists()
