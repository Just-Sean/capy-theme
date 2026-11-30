"""The editor tells the user when a base change dropped the theme as a default (#307)."""

import json

import pytest
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.urls import reverse

from capy_theme.models import Theme
from capy_theme.themes.active import activate, default_theme
from capy_theme.themes.publishing import publish

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def empty_cache():
    cache.clear()
    yield
    cache.clear()


def login(client, django_user_model, *codenames):
    user = django_user_model.objects.create_user("staff", password="pw", is_staff=True)
    user.user_permissions.set(
        Permission.objects.filter(content_type__app_label="capy_theme", codename__in=codenames)
    )
    client.force_login(user)
    return user


def save(client, theme, data):
    return client.post(
        reverse("capy_theme:editor_save", args=[theme.pk]),
        data=json.dumps(data),
        content_type="application/json",
    )


def test_saving_a_base_scheme_change_notifies_and_drops_the_default(client, django_user_model):
    login(client, django_user_model, "change_theme", "publish_theme")
    theme = Theme.objects.create(name="Main", slug="main", base="light")
    publish(theme)
    activate(theme)

    response = save(client, theme, {"base": "night"})

    assert response.status_code == 200
    notices = response.json()["notices"]
    assert any("no longer the default light theme" in notice for notice in notices)
    assert default_theme("light") is None


def test_an_ordinary_save_has_no_notices(client, django_user_model):
    login(client, django_user_model, "change_theme")
    theme = Theme.objects.create(name="Main", slug="main", base="light")
    response = save(client, theme, {"settings": {"colors": {"primary": "#3b82f6"}}})
    assert response.json()["notices"] == []
