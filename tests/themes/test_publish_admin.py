"""Tests for publishing from the admin (issue #12): the theme page's Save draft, Save
and publish, and Save, publish and activate buttons, the theme list's row buttons
(#273), and the revision list."""

import re
from datetime import timedelta

import pytest
from django.contrib.auth.models import Permission
from django.db import IntegrityError
from django.urls import reverse
from django.utils import timezone

from capy_theme.models import Theme, ThemeAssignment, ThemeRevision
from capy_theme.themes.active import activate, primary_theme
from capy_theme.themes.publishing import publish

from ..admin.test_admin_tabs_unchanged import _post_back

pytestmark = pytest.mark.django_db
CHANGELIST = reverse("admin:capy_theme_theme_changelist")


@pytest.fixture
def theme():
    return Theme.objects.create(name="Main", slug="main")


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_superuser("sean", "sean@example.com", "pw")


@pytest.fixture
def admin(client, user):
    client.force_login(user)
    return client


def change_url(theme):
    return reverse("admin:capy_theme_theme_change", args=[theme.pk])


def row_url(theme, action):
    return reverse(f"admin:capy_theme_theme_{action}", args=[theme.pk])


def press(client, theme, button, **extra):
    """Send the theme page back as it is, with one of its buttons pressed."""
    data = _post_back(client.get(change_url(theme)).content.decode())
    data[button] = ""
    data.update(extra)
    return client.post(change_url(theme), data)


def test_edit_page_has_the_three_buttons_with_descriptions_and_status(admin, theme):
    content = admin.get(change_url(theme)).content.decode()
    for button, words in [
        ("_capy_save", "Visitors see nothing until you publish."),
        ("_capy_publish", "makes this version of the theme live"),
        ("_capy_publish_activate", "makes this the default theme"),
    ]:
        assert f'name="{button}"' in content and words in content, button
    assert "Not published yet" in content  # the status line
    assert "Never published" in content  # the Publishing section's status, as before
    # One place: no Publish link at the top, no Django save buttons, no separate page.
    assert 'name="_save"' not in content and 'name="_addanother"' not in content
    assert 'name="_continue"' not in content
    assert "/publish/" not in content


def test_save_draft_stays_on_the_page_and_doesnt_publish(admin, theme):
    response = press(admin, theme, "_capy_save", base="cupcake")
    assert response.status_code == 302 and response.url == change_url(theme)
    theme.refresh_from_db()
    assert theme.base == "cupcake" and theme.live_revision is None
    assert (
        "won&#x27;t see it until it&#x27;s published"
        in admin.get(change_url(theme)).content.decode()
    )


def test_save_and_publish_publishes_the_saved_draft_with_the_note(admin, theme, user):
    response = press(admin, theme, "_capy_publish", base="cupcake", _capy_note=" Launch ")
    assert response.status_code == 302 and response.url == change_url(theme)
    theme.refresh_from_db()
    revision = theme.live_revision
    assert (revision.number, revision.note, revision.published_by) == (1, "Launch", user)
    assert revision.snapshot["base"] == "cupcake"  # what was just saved
    assert primary_theme() is None  # not activated


def test_save_publish_and_activate(admin, theme):
    response = press(admin, theme, "_capy_publish_activate")
    assert response.status_code == 302
    theme.refresh_from_db()
    assert theme.live_revision.number == 1
    assert primary_theme().pk == theme.pk
    content = admin.get(change_url(theme)).content.decode()
    assert "“Main” is now the default light theme." in content
    # Already the site's theme: no activate button.
    assert 'name="_capy_publish_activate"' not in content


def test_publishing_with_no_changes_says_so(admin, theme, user):
    publish(theme, user=user)
    response = press(admin, theme, "_capy_publish")
    assert response.status_code == 302
    assert "Nothing to publish" in admin.get(change_url(theme)).content.decode()
    assert theme.revisions.count() == 1


def test_publish_and_activate_with_no_changes_still_activates(admin, theme, user):
    publish(theme, user=user)
    press(admin, theme, "_capy_publish_activate")
    assert theme.revisions.count() == 1
    assert primary_theme().pk == theme.pk


def test_a_new_theme_can_be_saved_and_published_at_once(admin):
    add = reverse("admin:capy_theme_theme_add")
    data = _post_back(admin.get(add).content.decode())
    data.update({"name": "New", "slug": "new", "_capy_publish": ""})
    response = admin.post(add, data)
    theme = Theme.objects.get(slug="new")
    assert response.status_code == 302 and response.url == change_url(theme)
    assert theme.live_revision.number == 1


def test_edit_page_lists_revisions_read_only(admin, theme, user):
    publish(theme, user=user, note="First")
    response = admin.get(change_url(theme))
    content = response.content.decode()
    assert "Published revisions" in content
    assert "First" in content
    assert "revisions-0-DELETE" not in content  # no delete checkbox
    assert 'name="revisions-0-note"' not in content  # not editable


def test_saving_the_edit_form_doesnt_publish(admin, theme, user):
    publish(theme, user=user)
    data = {
        "name": "Main",
        "slug": "main",
        "base": "cupcake",
        "settings": "{}",
        "assets-TOTAL_FORMS": "0",
        "assets-INITIAL_FORMS": "0",
        "revisions-TOTAL_FORMS": "1",
        "revisions-INITIAL_FORMS": "1",
        "revisions-MIN_NUM_FORMS": "0",
        "revisions-MAX_NUM_FORMS": "1000",
    }
    response = admin.post(change_url(theme), data)
    assert response.status_code == 302, response.content
    theme.refresh_from_db()
    assert theme.base == "cupcake"
    assert theme.live_revision.snapshot["base"] == "light"
    assert theme.has_unpublished_changes


def test_list_shows_live_revision_and_unpublished_changes(admin, theme, user):
    publish(theme, user=user)
    response = admin.get(reverse("admin:capy_theme_theme_changelist"))
    assert response.status_code == 200
    assert b"Live revision" in response.content
    assert b"Unpublished changes" in response.content


def test_a_simultaneous_publish_is_explained(admin, theme, monkeypatch):
    # Simulates someone else publishing at the same moment: the database
    # refuses the duplicate revision number.
    def collide(*args, **kwargs):
        raise IntegrityError("duplicate revision number")

    monkeypatch.setattr("capy_theme.admin.save_publish.publish", collide)
    response = admin.post(row_url(theme, "publish_now"), follow=True)
    assert response.status_code == 200
    assert b"Someone else just published this theme" in response.content
    assert not ThemeRevision.objects.exists()


def test_staff_without_change_permission_cant_publish(client, theme, django_user_model):
    viewer = django_user_model.objects.create_user("viewer", password="pw", is_staff=True)
    client.force_login(viewer)
    for action in ("publish_now", "publish_activate", "activate"):
        assert client.post(row_url(theme, action)).status_code == 403
    assert not ThemeRevision.objects.exists()


def test_publishing_explains_an_invalid_draft(client, django_user_model, theme, settings):
    # Issue #186: the draft uses a base the project no longer allows (the setting
    # changed after it was saved), so publishing is refused with the reason.
    # A staff user with only the permissions publishing needs.
    staff = django_user_model.objects.create_user("publisher", password="pw", is_staff=True)
    staff.user_permissions.set(
        Permission.objects.filter(codename__in=["view_theme", "change_theme", "publish_theme"])
    )
    client.force_login(staff)
    Theme.objects.filter(pk=theme.pk).update(base="cupcake")
    settings.CAPY_THEME_BUILTIN_THEMES = ["light", "dark"]
    response = client.post(row_url(theme, "publish_now"), follow=True)
    content = response.content.decode()
    assert "Can&#x27;t publish:" in content
    assert "&#x27;cupcake&#x27; is not an available daisyUI theme." in content
    assert not ThemeRevision.objects.exists()


def test_activate_with_a_removed_base_shows_an_error_not_a_500(admin, theme):
    # Bug C (#307): a published theme whose daisyUI base was later removed has no
    # scheme; activating it must explain that, not raise a NOT NULL 500.
    publish(theme)
    Theme.objects.filter(pk=theme.pk).update(base="not-a-real-daisyui-base")
    response = admin.post(row_url(theme, "activate"), follow=True)
    assert response.status_code == 200  # followed the redirect, not a 500
    assert "no longer exists in daisyUI" in response.content.decode()
    assert not ThemeAssignment.objects.exists()


# The theme list's row buttons (#273)


def row_buttons(client, theme):
    content = client.get(CHANGELIST).content.decode()
    row = content[content.index(f"/{theme.pk}/change/") :]
    return row[: row.index("</tr>")]


def test_the_list_has_publish_buttons_on_each_row(admin, theme, user):
    row = row_buttons(admin, theme)
    assert ">Publish<" in row and ">Publish and activate<" in row
    assert ">Activate<" not in row  # never published
    assert 'form="changelist-form"' in row and 'formmethod="post"' in row
    assert "activate_theme" not in admin.get(CHANGELIST).content.decode()  # no dropdown action
    publish(theme, user=user)
    row = row_buttons(admin, theme)
    assert ">Publish<" not in row and ">Activate<" in row  # nothing new to publish
    activate(theme)
    assert "—" in row_buttons(admin, theme)  # published and the site's theme


def test_the_row_buttons_publish_and_activate(admin, theme):
    response = admin.post(row_url(theme, "publish_now"))
    assert response.status_code == 302 and response.url == CHANGELIST
    theme.refresh_from_db()
    assert theme.live_revision.number == 1 and primary_theme() is None
    other = Theme.objects.create(name="Other", slug="other")
    admin.post(row_url(other, "publish_activate"))
    assert primary_theme().pk == other.pk
    admin.post(row_url(theme, "activate"))
    assert primary_theme().pk == theme.pk


def test_activating_an_unpublished_theme_is_refused(admin, theme):
    response = admin.post(row_url(theme, "activate"), follow=True)
    assert "Publish “Main” before activating it." in response.content.decode()
    assert primary_theme() is None


def test_the_row_buttons_only_accept_post(admin, theme):
    for action in ("publish_now", "publish_activate", "activate"):
        assert admin.get(row_url(theme, action)).status_code == 405
    assert not ThemeRevision.objects.exists()


# QA for #273: edge cases


ADD = reverse("admin:capy_theme_theme_add")


def test_a_non_numeric_id_on_the_theme_page_isnt_a_server_error(admin):
    # Django's own change page redirects for an id that can't exist; it must not crash.
    response = admin.get("/admin/capy_theme/theme/abc/change/")
    assert response.status_code == 302


@pytest.mark.parametrize("path", ["publish-now", "publish-and-activate", "activate"])
def test_a_non_numeric_id_on_a_row_button_is_not_found(admin, path):
    assert admin.post(f"/admin/capy_theme/theme/abc/{path}/").status_code == 404


@pytest.mark.parametrize("action", ["publish_now", "publish_activate", "activate"])
def test_a_row_button_for_a_missing_theme_is_not_found(admin, action):
    assert admin.post(reverse(f"admin:capy_theme_theme_{action}", args=[999])).status_code == 404


def test_save_draft_in_a_popup_closes_the_popup(admin):
    # The Scheduled theme and Site theme pages add a theme in a popup ("+").
    url = ADD + "?_popup=1"
    data = _post_back(admin.get(url).content.decode())
    data.update({"name": "Pop", "slug": "pop", "_capy_save": "", "_popup": "1"})
    response = admin.post(url, data)
    assert response.status_code == 200  # Django's popup response, not a redirect
    assert Theme.objects.filter(slug="pop").exists()


def test_an_add_only_user_isnt_sent_to_a_page_they_cant_open(client, django_user_model):
    user = django_user_model.objects.create_user("adder", password="pw", is_staff=True)
    user.user_permissions.set(Permission.objects.filter(codename="add_theme"))
    client.force_login(user)
    data = _post_back(client.get(ADD).content.decode())
    data.update({"name": "New", "slug": "new", "_capy_save": ""})
    response = client.post(ADD, data)
    assert response.status_code == 302
    assert client.get(response.url).status_code == 200


def test_the_publish_note_survives_a_form_error(admin, theme):
    response = press(admin, theme, "_capy_publish", slug="", _capy_note="Launch notes")
    assert response.status_code == 200
    assert 'value="Launch notes"' in response.content.decode()


def running_schedule(theme):
    now = timezone.now()
    return ThemeAssignment.objects.create(
        theme=theme, site="", starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=1)
    )


def test_activate_during_a_running_schedule_doesnt_claim_success(admin, theme, user):
    publish(theme, user=user)
    sale = Theme.objects.create(name="Sale", slug="sale")
    publish(sale, user=user)
    running_schedule(sale)
    content = admin.post(row_url(theme, "activate"), follow=True).content.decode()
    if "“Main” is now the default light theme." in content:
        assert primary_theme().pk == theme.pk, "told it's showing; Sale still is"
    # It says what happened instead: the default changed, the schedule still shows.
    both = "“Main” is now the default light theme, but a theme schedule is showing “Sale”"
    assert both in content


def test_the_default_theme_isnt_offered_activate_during_a_schedule(admin, theme, user):
    publish(theme, user=user)
    activate(theme)
    sale = Theme.objects.create(name="Sale", slug="sale")
    publish(sale, user=user)
    running_schedule(sale)
    assert 'name="_capy_publish_activate"' not in admin.get(change_url(theme)).content.decode()


def test_a_scheduled_theme_can_still_be_made_the_default(admin, user):
    sale = Theme.objects.create(name="Sale", slug="sale")
    publish(sale, user=user)
    running_schedule(sale)
    assert ">Activate<" in row_buttons(admin, sale)


# Coverage (passing)


def test_without_a_capy_button_django_buttons_still_work(admin, theme):
    for button, where in [("_save", CHANGELIST), ("_addanother", ADD), ("_continue", None)]:
        response = press(admin, theme, button, base="cupcake")
        assert response.status_code == 302
        assert response.url == (where or change_url(theme))
    assert not ThemeRevision.objects.exists()


def test_several_buttons_at_once_do_the_first_one(admin, theme):
    data = _post_back(admin.get(change_url(theme)).content.decode())
    data.update({"_capy_save": "", "_capy_publish_activate": ""})
    admin.post(change_url(theme), data)
    assert not ThemeRevision.objects.exists() and primary_theme() is None
    data = _post_back(admin.get(change_url(theme)).content.decode())
    data.update({"_capy_publish": "", "_capy_publish_activate": ""})
    admin.post(change_url(theme), data)
    theme.refresh_from_db()
    assert theme.live_revision.number == 1 and primary_theme() is None


def test_a_very_long_note_is_cut_to_2000_characters(admin, theme):
    press(admin, theme, "_capy_publish", _capy_note="é" * 5000)
    theme.refresh_from_db()
    assert theme.live_revision.note == "é" * 2000


def test_a_form_error_publishes_and_activates_nothing(admin, theme):
    response = press(admin, theme, "_capy_publish_activate", slug="")
    assert response.status_code == 200
    assert "Not published yet" in response.content.decode()
    assert not ThemeRevision.objects.exists() and primary_theme() is None


def test_view_only_users_have_no_buttons_and_cant_post_them(client, django_user_model, theme):
    viewer = django_user_model.objects.create_user("viewer", password="pw", is_staff=True)
    viewer.user_permissions.set(
        Permission.objects.filter(codename__in=["view_theme", "publish_theme"])
    )
    client.force_login(viewer)
    content = client.get(change_url(theme)).content.decode()
    assert 'name="_capy_save"' not in content and 'name="_capy_publish"' not in content
    response = client.post(change_url(theme), {"_capy_publish": "", "name": "X", "slug": "x"})
    assert response.status_code == 403
    assert not ThemeRevision.objects.exists()


@pytest.mark.parametrize("action", ["publish_now", "publish_activate", "activate"])
def test_row_buttons_need_login(client, theme, action):
    response = client.post(row_url(theme, action))
    assert response.status_code == 302 and "login" in response.url
    assert not ThemeRevision.objects.exists()


def test_activating_the_site_theme_again_keeps_one_assignment(admin, theme, user):
    publish(theme, user=user)
    activate(theme)
    assert admin.post(row_url(theme, "activate")).status_code == 302
    assert ThemeAssignment.objects.count() == 1 and primary_theme().pk == theme.pk


def test_the_status_line_and_active_column_agree_after_activating(admin, theme, user):
    other = Theme.objects.create(name="Other", slug="other")
    for each in (theme, other):
        publish(each, user=user)
    activate(other)
    admin.get(CHANGELIST)  # both pages seen while Other is the site's theme
    admin.get(change_url(theme))
    admin.post(row_url(theme, "activate"))
    page = admin.get(change_url(theme)).content.decode()
    assert "<dt>Default light theme</dt><dd>Yes</dd>" in page
    assert "icon-yes" in row_buttons(admin, theme)
    assert "icon-no" in row_buttons(admin, other)


# Second round (#273 review fixes)


def test_the_status_says_when_a_schedule_shows_another_theme(admin, theme, user):
    publish(theme, user=user)
    activate(theme)
    sale = Theme.objects.create(name="Sale", slug="sale")
    publish(sale, user=user)
    running_schedule(sale)
    content = admin.get(change_url(theme)).content.decode()
    assert "<dt>Default light theme</dt><dd>Yes</dd>" in content
    assert "<dt>Showing now</dt><dd>“Sale”, because a theme schedule is running</dd>" in content
    sale_page = admin.get(change_url(sale)).content.decode()
    assert "No (the default is “Main”)" in sale_page
    assert 'name="_capy_publish_activate"' in sale_page  # Sale can still be made the default


def test_publishing_buttons_ask_first_and_save_draft_doesnt(admin, theme):
    content = admin.get(change_url(theme)).content.decode()
    save = content[content.index('name="_capy_save"') - 120 : content.index('name="_capy_save"')]
    assert "data-capy-confirm" not in save
    assert content.count("data-capy-confirm=") == 2  # Save and publish; ... and activate
    assert "capy_theme/admin/confirm.js" in content
    listing = admin.get(CHANGELIST).content.decode()
    assert "capy_theme/admin/confirm.js" in listing
    row = row_buttons(admin, theme)
    assert (
        'data-capy-confirm="Publish “Main”? Visitors will see it wherever it&#x27;s used."' in row
    )


def test_the_buttons_look_like_admin_buttons(admin, theme):
    content = admin.get(change_url(theme)).content.decode()
    assert 'class="button default" name="_capy_save"' in content
    assert 'class="button" name="_capy_publish"' in content


def test_the_note_is_above_the_buttons_and_a_draft_save_says_its_not_kept(admin, theme):
    content = admin.get(change_url(theme)).content.decode()
    assert content.index('name="_capy_note"') < content.index('name="_capy_save"')
    press(admin, theme, "_capy_save", _capy_note="For later")
    page = admin.get(change_url(theme)).content.decode()
    assert "The note wasn&#x27;t kept: notes are only kept when you publish." in page
    assert not ThemeRevision.objects.exists()


def test_a_popup_has_no_activate_button(admin):
    content = admin.get(ADD + "?_popup=1").content.decode()
    assert 'name="_capy_publish"' in content
    assert 'name="_capy_publish_activate"' not in content


def test_view_only_users_get_a_close_link(client, django_user_model, theme):
    viewer = django_user_model.objects.create_user("viewer", password="pw", is_staff=True)
    viewer.user_permissions.set(Permission.objects.filter(codename="view_theme"))
    client.force_login(viewer)
    content = client.get(change_url(theme)).content.decode()
    assert 'class="closelink">Close</a>' in content


def test_the_delete_link_keeps_the_lists_filters(admin, theme):
    filters = "_changelist_filters=base%3Dlight"
    content = admin.get(change_url(theme) + "?" + filters).content.decode()
    assert re.search(r'href="[^"]*/delete/\?_changelist_filters=base%3Dlight"', content)


def test_row_buttons_go_back_to_the_filtered_list(admin, theme):
    listing = CHANGELIST + "?q=Main"
    response = admin.post(row_url(theme, "publish_now"), HTTP_REFERER="http://testserver" + listing)
    assert response.url == "http://testserver" + listing
    elsewhere = admin.post(row_url(theme, "activate"), HTTP_REFERER="https://evil.example/")
    assert elsewhere.url == CHANGELIST  # never back to another site


# Third round (#273 review fixes)

FILTERS = "_changelist_filters=base%3Dlight"


@pytest.mark.parametrize("button", ["_capy_save", "_capy_publish", "_capy_publish_activate"])
def test_the_buttons_keep_the_lists_filters_like_save_and_continue(admin, theme, button):
    url = change_url(theme) + "?" + FILTERS
    data = _post_back(admin.get(url).content.decode())
    data[button] = ""
    response = admin.post(url, data)
    assert response.status_code == 302
    assert FILTERS in response.url


def test_save_draft_on_add_keeps_the_lists_filters(admin):
    url = ADD + "?" + FILTERS
    data = _post_back(admin.get(url).content.decode())
    data.update({"name": "New", "slug": "new", "_capy_save": ""})
    response = admin.post(url, data)
    assert response.status_code == 302 and FILTERS in response.url


def test_the_delete_link_keeps_the_filters_after_save_draft(admin, theme):
    url = change_url(theme) + "?" + FILTERS
    data = _post_back(admin.get(url).content.decode())
    data["_capy_save"] = ""
    response = admin.post(url, data, follow=True)
    assert f"/delete/?{FILTERS}" in response.content.decode()


def test_the_status_after_a_form_error_describes_the_saved_draft(admin, theme, user):
    publish(theme, user=user)
    response = press(admin, theme, "_capy_publish", slug="", base="cupcake")
    assert response.status_code == 200
    theme.refresh_from_db()
    assert not theme.has_unpublished_changes  # nothing was saved
    assert "Matches the published version" in response.content.decode()


def test_an_add_only_user_gets_one_success_message(client, django_user_model):
    user = django_user_model.objects.create_user("adder", password="pw", is_staff=True)
    user.user_permissions.set(Permission.objects.filter(codename="add_theme"))
    client.force_login(user)
    data = _post_back(client.get(ADD).content.decode())
    data.update({"name": "New", "slug": "new", "_capy_save": ""})
    content = client.post(ADD, data, follow=True).content.decode()
    assert content.count("successfully") + content.count("Draft of “New” saved") == 1


def test_a_popup_save_leaves_no_message_for_the_next_page(admin):
    url = ADD + "?_to_field=id&_popup=1"
    data = _post_back(admin.get(url).content.decode())
    data.update({"name": "Pop", "slug": "pop", "_capy_save": "", "_popup": "1", "_to_field": "id"})
    admin.post(url, data)
    assert "Draft of “Pop” saved" not in admin.get(reverse("admin:index")).content.decode()


def test_a_publisher_who_cant_view_themes_lands_somewhere_they_can_open(
    client, django_user_model, theme
):
    user = django_user_model.objects.create_user("pub", password="pw", is_staff=True)
    user.user_permissions.set(Permission.objects.filter(codename="publish_theme"))
    client.force_login(user)
    response = client.post(row_url(theme, "publish_now"))
    assert response.status_code == 302
    assert client.get(response.url).status_code == 200


def test_the_list_doesnt_query_the_default_theme_for_every_row(
    admin, user, django_assert_max_num_queries
):
    for number in range(8):
        publish(Theme.objects.create(name=f"T{number}", slug=f"t{number}"), user=user)
    admin.get(CHANGELIST)  # warm up (sessions, cache)
    with django_assert_max_num_queries(60) as captured:
        admin.get(CHANGELIST)
    assignments = [q for q in captured.captured_queries if "themeassignment" in q["sql"].lower()]
    assert len(assignments) <= 3, len(assignments)


@pytest.mark.parametrize(("show_delete", "shown"), [(False, False), (True, True), (None, True)])
def test_the_delete_link_honors_show_delete(rf, theme, show_delete, shown):
    from django.template.loader import render_to_string

    context = {
        "change": True,
        "has_delete_permission": True,
        "has_change_permission": True,
        "original": theme,
        "opts": Theme._meta,
        "preserved_filters": "",
        "capy_status": [],
    }
    if show_delete is not None:  # None: not set at all, as usual
        context["show_delete"] = show_delete
    html = render_to_string("capy_theme/admin/save_publish.html", context, rf.get("/"))
    assert ('class="deletelink"' in html) is shown


def test_the_delete_and_close_links_get_djangos_button_look(admin, theme):
    content = admin.get(change_url(theme)).content.decode()
    link = content[content.index('class="deletelink"') - 200 : content.index('class="deletelink"')]
    assert 'class="submit-row capy-save-publish-links"' in link


# QA, third round (#273): filters, popups, odd permissions, the list's annotation

ODD = "_changelist_filters=" + "q%3D%C3%A9t%C3%A9%2B%2523%2520x%26base%3Dlight%26p%3D1"
ODD_IN_LINKS = "q=%C3%A9t%C3%A9+%23+x&amp;base=light&amp;p=1"  # Django re-encodes


def _messages(client):
    """The messages waiting for the next page (the admin index shows them)."""
    return [m.message for m in client.get(reverse("admin:index")).context["messages"]]


def _template_names(response):
    return [t.name for t in response.templates]


@pytest.mark.parametrize("button", ["_capy_save", "_capy_publish", "_capy_publish_activate"])
def test_qa_odd_filters_survive_each_button_and_the_next_page(admin, theme, button):
    url = change_url(theme) + "?" + ODD
    data = _post_back(admin.get(url).content.decode())
    data[button] = ""
    response = admin.post(url, data)
    assert response.status_code == 302
    assert response.url == change_url(theme) + "?" + ODD
    page = admin.get(response.url)
    assert page.status_code == 200
    # The Delete link and the form itself keep them for the next round.
    assert f"/delete/?{ODD}" in page.content.decode()
    assert f'="?{ODD}"' in page.content.decode()


@pytest.mark.parametrize("button", ["_capy_save", "_capy_publish", "_capy_publish_activate"])
def test_qa_add_page_buttons_keep_odd_filters(admin, button):
    url = ADD + "?" + ODD
    data = _post_back(admin.get(url).content.decode())
    data.update({"name": "New", "slug": "new", button: ""})
    response = admin.post(url, data)
    theme = Theme.objects.get(slug="new")
    assert response.status_code == 302
    assert response.url == change_url(theme) + "?" + ODD


@pytest.mark.parametrize(
    ("button", "published", "activated"),
    [
        ("_capy_save", False, False),
        ("_capy_publish", True, False),
        ("_capy_publish_activate", True, True),
    ],
)
def test_qa_popup_add_answers_as_a_popup_and_leaves_no_message(admin, button, published, activated):
    url = ADD + "?_to_field=id&_popup=1"
    data = _post_back(admin.get(url).content.decode())
    data.update({"name": "Pop", "slug": "pop", button: "", "_popup": "1", "_to_field": "id"})
    response = admin.post(url, data)
    theme = Theme.objects.get(slug="pop")
    assert response.status_code == 200
    assert "admin/popup_response.html" in _template_names(response)
    assert (theme.live_revision is not None) is published
    assert (getattr(primary_theme(), "pk", None) == theme.pk) is activated
    assert _messages(admin) == []


@pytest.mark.parametrize("button", ["_capy_save", "_capy_publish", "_capy_publish_activate"])
def test_qa_popup_change_answers_as_a_popup_and_leaves_no_message(admin, theme, button):
    url = change_url(theme) + "?_to_field=id&_popup=1"
    data = _post_back(admin.get(url).content.decode())
    data.update({button: "", "_popup": "1", "_to_field": "id"})
    response = admin.post(url, data)
    assert response.status_code == 200
    assert "admin/popup_response.html" in _template_names(response)
    theme.refresh_from_db()
    assert (theme.live_revision is not None) is (button != "_capy_save")
    assert _messages(admin) == []


def test_qa_popup_with_filters_still_answers_as_a_popup(admin, theme):
    url = change_url(theme) + "?_popup=1&_to_field=id&" + ODD
    data = _post_back(admin.get(url).content.decode())
    data.update({"_capy_publish": "", "_popup": "1", "_to_field": "id"})
    response = admin.post(url, data)
    assert response.status_code == 200
    assert "admin/popup_response.html" in _template_names(response)


def test_qa_popup_for_a_non_publisher_keeps_the_refusal(client, django_user_model, theme):
    # A user who can't publish has no publish button, but a stale page (permission
    # removed after it was opened) can still send _capy_publish. The popup closes;
    # the refusal is kept for the next page, so they learn nothing was published.
    user = django_user_model.objects.create_user("ed", password="pw", is_staff=True)
    user.user_permissions.set(
        Permission.objects.filter(codename__in=["view_theme", "change_theme"])
    )
    client.force_login(user)
    url = change_url(theme) + "?_to_field=id&_popup=1"
    data = _post_back(client.get(url).content.decode())
    data.update({"_capy_publish": "", "_popup": "1", "_to_field": "id"})
    response = client.post(url, data)
    assert response.status_code == 200
    assert _messages(client) == ["The draft was saved, but you can't publish themes."]


def test_qa_add_only_publisher_gets_a_page_they_can_open(client, django_user_model):
    user = django_user_model.objects.create_user("adder", password="pw", is_staff=True)
    user.user_permissions.set(
        Permission.objects.filter(codename__in=["add_theme", "publish_theme"])
    )
    client.force_login(user)
    data = _post_back(client.get(ADD).content.decode())
    data.update({"name": "New", "slug": "new", "_capy_publish_activate": ""})
    response = client.post(ADD, data)
    assert response.status_code == 302
    assert client.get(response.url).status_code == 200
    assert Theme.objects.get(slug="new").live_revision is not None
    assert primary_theme().slug == "new"


@pytest.mark.parametrize("action", ["publish_now", "publish_activate", "activate"])
def test_qa_publisher_without_view_sees_the_message_where_they_land(
    client, django_user_model, theme, user, action
):
    if action == "activate":
        publish(theme, user=user)
    pub = django_user_model.objects.create_user("pub", password="pw", is_staff=True)
    pub.user_permissions.set(Permission.objects.filter(codename="publish_theme"))
    client.force_login(pub)
    response = client.post(row_url(theme, action), HTTP_REFERER="http://testserver" + CHANGELIST)
    assert response.status_code == 302 and response.url == reverse("admin:index")
    page = client.get(response.url)
    assert page.status_code == 200
    assert "Main" in " ".join(m.message for m in page.context["messages"])


def test_qa_status_after_a_failed_post_for_the_default_theme(admin, theme, user):
    publish(theme, user=user)
    activate(theme)
    response = press(admin, theme, "_capy_publish", slug="")
    assert response.status_code == 200
    content = response.content.decode()
    status = content[content.index("capy-save-publish-status") :]
    status = status[: status.index("</dl>")]
    assert "Matches the published version" in status
    assert "<dt>Default light theme</dt><dd>Yes</dd>" in status
    assert 'name="_capy_publish_activate"' not in content


def test_qa_failed_post_keeps_what_was_typed_in_the_form(admin, theme):
    response = press(admin, theme, "_capy_save", slug="", name="Typed name")
    assert response.status_code == 200
    assert 'value="Typed name"' in response.content.decode()


def test_qa_post_for_a_theme_deleted_after_the_page_was_opened(admin, theme):
    data = _post_back(admin.get(change_url(theme)).content.decode())
    data["_capy_publish"] = ""
    Theme.objects.filter(pk=theme.pk).delete()
    response = admin.post(change_url(theme), data)
    assert response.status_code == 302  # Django's "doesn't exist" redirect, not a crash


def test_qa_theme_deleted_while_a_failed_post_is_checked(admin, theme, monkeypatch):
    # Someone deletes the theme while this POST is being checked, and the form fails.
    from capy_theme.admin.theme_form import ThemeForm

    original = ThemeForm.clean

    def clean(form):
        Theme.objects.filter(pk=theme.pk).delete()
        return original(form)

    data = _post_back(admin.get(change_url(theme)).content.decode())
    data.update({"_capy_save": "", "slug": ""})
    monkeypatch.setattr(ThemeForm, "clean", clean)
    response = admin.post(change_url(theme), data)
    assert response.status_code in (200, 302, 404)


def _published_themes(user, count):
    themes = []
    for number in range(count):
        theme = Theme.objects.create(name=f"T{number:02}", slug=f"t{number:02}")
        publish(theme, user=user)
        themes.append(theme)
    return themes


def _row(content, theme):
    row = content[content.index(f"/{theme.pk}/change/") :]
    return row[: row.index("</tr>")]


def test_qa_list_search_filter_order_and_count_with_the_annotation(admin, user):
    themes = _published_themes(user, 5)
    activate(themes[2])
    for query in ("?q=T02", "?base__exact=light", "?o=1", "?o=-7", "?o=8.-1", "?all="):
        response = admin.get(CHANGELIST + query)
        assert response.status_code == 200, query
    response = admin.get(CHANGELIST + "?q=T02")
    assert response.context["cl"].result_count == 1
    assert response.context["cl"].full_result_count == 5
    assert ">Activate<" not in _row(response.content.decode(), themes[2])
    assert ">Activate<" in row_buttons(admin, themes[1])


def test_qa_list_pagination_marks_the_default_on_every_page(admin, user, monkeypatch):
    from capy_theme.admin.theme_admin import ThemeAdmin

    monkeypatch.setattr(ThemeAdmin, "list_per_page", 2)
    themes = _published_themes(user, 5)
    activate(themes[4])
    last = admin.get(CHANGELIST + "?o=1&p=3")
    assert last.context["cl"].result_count == 5
    assert ">Activate<" not in _row(last.content.decode(), themes[4])
    first = admin.get(CHANGELIST + "?o=1&p=1").content.decode()
    assert ">Activate<" in _row(first, themes[0])


def test_qa_delete_action_works_with_the_annotated_list(admin, user):
    themes = _published_themes(user, 3)
    activate(themes[0])
    data = {"action": "delete_selected", "_selected_action": [str(t.pk) for t in themes]}
    confirm = admin.post(CHANGELIST, data)
    assert confirm.status_code == 200 and b"Are you sure" in confirm.content
    done = admin.post(CHANGELIST, {**data, "post": "yes"})
    assert done.status_code == 302
    assert not Theme.objects.exists() and not ThemeAssignment.objects.exists()


def test_qa_delete_and_history_pages_work_with_the_annotation(admin, theme, user):
    publish(theme, user=user)
    activate(theme)
    for name in ("delete", "history"):
        url = reverse(f"admin:capy_theme_theme_{name}", args=[theme.pk])
        assert admin.get(url).status_code == 200, name
    delete = reverse("admin:capy_theme_theme_delete", args=[theme.pk])
    response = admin.post(delete, {"post": "yes"})
    assert response.status_code == 302 and not Theme.objects.exists()


def test_qa_import_and_export_pages_still_work(admin, theme):
    assert admin.get(reverse("admin:capy_theme_theme_import")).status_code == 200
    export = reverse("admin:capy_theme_theme_export", args=[theme.pk])
    assert admin.get(export).status_code == 200


def test_qa_close_link_for_a_viewer_keeps_odd_filters(client, django_user_model, theme):
    viewer = django_user_model.objects.create_user("viewer", password="pw", is_staff=True)
    viewer.user_permissions.set(Permission.objects.filter(codename="view_theme"))
    client.force_login(viewer)
    content = client.get(change_url(theme) + "?" + ODD).content.decode()
    assert 'class="closelink"' in content and 'class="deletelink"' not in content
    link = content[: content.index('class="closelink"')]
    assert ODD_IN_LINKS in link[link.rindex("<a ") :]
    assert 'name="_capy_save"' not in content


def test_qa_show_delete_false_from_extra_context_hides_delete(rf, theme, user):
    from django.contrib.admin.sites import site

    request = rf.get(change_url(theme))
    request.user = user
    response = site._registry[Theme].change_view(
        request, str(theme.pk), extra_context={"show_delete": False}
    )
    assert 'class="deletelink"' not in response.render().content.decode()


def test_qa_no_delete_or_close_link_in_a_popup(admin, theme):
    content = admin.get(change_url(theme) + "?_popup=1&_to_field=id").content.decode()
    assert 'class="deletelink"' not in content and 'class="closelink"' not in content


def test_qa_the_annotation_as_a_url_filter_isnt_a_server_error(admin, theme, user):
    publish(theme, user=user)
    activate(theme)
    for query in ("?capy_is_default=1", "?capy_is_default=x", "?o=99"):
        assert admin.get(CHANGELIST + query).status_code in (200, 302), query


def test_qa_a_failed_publish_in_a_popup_still_closes_the_popup(admin, theme, monkeypatch):
    from django.core.exceptions import ValidationError

    def refuse(*args, **kwargs):
        raise ValidationError("not allowed")

    monkeypatch.setattr("capy_theme.admin.save_publish.publish", refuse)
    url = change_url(theme) + "?_to_field=id&_popup=1"
    data = _post_back(admin.get(url).content.decode())
    data.update({"_capy_publish": "", "_popup": "1", "_to_field": "id"})
    response = admin.post(url, data)
    assert "admin/popup_response.html" in _template_names(response)
    theme.refresh_from_db()
    assert theme.live_revision is None
    # Only success is left out in a popup; a refusal is kept for the next page.
    assert _messages(admin) == ["Can't publish: not allowed"]
