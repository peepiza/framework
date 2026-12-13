from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rehearsals.models import Rehearsal
from rehearsals.forms import RehearsalForm
from rooms.models import Room

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize('name',
                         ['rehearsals:rehearsals',
                          'rehearsals:rehearsal_create',
                          'profile',
                          'profile_edit'])
def test_login_required(client, name):
    assert client.get(reverse(name)).status_code == 302


@pytest.mark.parametrize('status,valid', [('active', False),
                         ('cancelled', True), ('completed', True)])
def test_conflicts(rehearsal, payload, status, valid):
    rehearsal.status = status
    rehearsal.save(update_fields=['status'])
    assert RehearsalForm(payload).is_valid() == valid


def test_past(payload):
    assert not RehearsalForm(
        {**payload, 'rehearsal_date': timezone.localdate() - timedelta(days=1)}).is_valid()


def test_capacity(payload):
    Room.objects.filter(pk=payload['room']).update(capacity=1)
    assert not RehearsalForm(payload).is_valid()


def test_create(client, owner, payload):
    client.force_login(owner)
    assert client.post(reverse('rehearsals:rehearsal_create'), payload).status_code == 302
    assert Rehearsal.objects.get().owner == owner


def test_foreign_access(client, django_user_model, rehearsal):
    client.force_login(django_user_model.objects.create_user('other'))
    for name in ('rehearsal_detail', 'rehearsal_edit'):
        assert client.get(reverse('rehearsals:' + name, args=[rehearsal.pk])).status_code == 404
    assert client.post(
        reverse(
            'rehearsals:rehearsal_cancel',
            args=[
                rehearsal.pk])).status_code == 404
    assert not client.get(reverse('rehearsals:rehearsals')).context['rehearsals']


def test_cancel(client, owner, rehearsal):
    client.force_login(owner)
    url = reverse('rehearsals:rehearsal_cancel', args=[rehearsal.pk])
    assert client.get(url).status_code == 405
    assert client.post(url).status_code == 302
    rehearsal.refresh_from_db()
    assert rehearsal.status == 'cancelled'


def test_registration(client, django_user_model):
    response = client.post(
        reverse('register'),
        dict(
            username='newuser',
            email='new@example.test',
            password1='Strong-pass-842!',
            password2='Strong-pass-842!'))
    assert response.status_code == 302
    assert django_user_model.objects.get(username='newuser').check_password('Strong-pass-842!')


def test_profile(client, owner):
    client.force_login(owner)
    assert client.post(
        reverse('profile_edit'),
        dict(
            username='another-login',
            email=owner.email,
            name='Anna',
            first_name='Anna')).status_code == 302
    owner.refresh_from_db()
    assert owner.first_name == 'Anna'
    assert owner.name == 'Anna'
    assert owner.username == 'owner'


def test_password_reset(client, owner, mailoutbox, settings):
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    assert client.post(reverse('password_reset'), {'email': owner.email}).status_code == 302
    assert len(mailoutbox) == 1


def test_room_photo_permission(client, owner, payload):
    from django.contrib.auth.models import Permission

    client.force_login(owner)
    url = reverse('rooms:room_image', args=[payload['room']])
    assert client.get(url).status_code == 403
    owner.user_permissions.add(Permission.objects.get(
        content_type__app_label='rooms', codename='change_room_image',
    ))
    assert client.get(url).status_code == 200
    owner.user_permissions.clear()
    assert client.get(url).status_code == 403


def test_login_logout(client, owner):
    response = client.post(reverse('login'), {
        'username': owner.username,
        'password': 'Strong-pass-842!',
    })
    assert response.url == reverse('rehearsals:rehearsals')
    assert client.get(reverse('profile')).status_code == 200
    assert client.post(reverse('logout')).url == reverse('homepage:index')
    assert client.get(reverse('profile')).status_code == 302


def test_rehearsal_relations_and_querysets(rehearsal):
    assert rehearsal.room.rehearsals.get() == rehearsal
    assert rehearsal.band.rehearsals.get() == rehearsal
    assert rehearsal.owner.rehearsals.get() == rehearsal
    assert list(Rehearsal.objects.active().for_date(rehearsal.rehearsal_date)) == [rehearsal]
    assert not Rehearsal.objects.active().for_date(rehearsal.rehearsal_date + timedelta(days=1))
    rehearsal.status = Rehearsal.Status.CANCELLED
    rehearsal.save(update_fields=['status'])
    assert list(Rehearsal.objects.cancelled()) == [rehearsal]
    rehearsal.status = Rehearsal.Status.COMPLETED
    rehearsal.save(update_fields=['status'])
    assert list(Rehearsal.objects.completed()) == [rehearsal]
    assert not Rehearsal.objects.active()


def test_owner_list_and_detail(client, owner, rehearsal, django_user_model):
    other = django_user_model.objects.create_user('other')
    foreign = Rehearsal.objects.create(
        band=rehearsal.band, room=rehearsal.room, owner=other,
        rehearsal_date=rehearsal.rehearsal_date + timedelta(days=1),
        start_time=rehearsal.start_time,
    )
    client.force_login(owner)
    list_url = reverse('rehearsals:rehearsals')
    detail_url = reverse('rehearsals:rehearsal_detail', args=[rehearsal.pk])
    assert list_url == '/rehearsals/'
    assert detail_url == f'/rehearsals/{rehearsal.pk}/'
    assert reverse('rehearsals:rehearsal_edit', args=[rehearsal.pk]) == detail_url + 'edit/'
    assert list(client.get(list_url).context['rehearsals']) == [rehearsal]
    response = client.get(detail_url)
    assert response.status_code == 200
    assert response.context['rehearsal'] == rehearsal
    assert rehearsal.room.name in response.content.decode()
    missing_url = reverse('rehearsals:rehearsal_detail', args=[foreign.pk + 1])
    assert client.get(missing_url).status_code == 404
    client.force_login(other)
    assert list(client.get(list_url).context['rehearsals']) == [foreign]
