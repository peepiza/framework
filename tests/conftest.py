from datetime import time, timedelta

import pytest
from django.utils import timezone

from rehearsals.models import Band, Rehearsal
from rooms.models import Room


@pytest.fixture
def owner(django_user_model):
    return django_user_model.objects.create_user(
        'owner', password='Strong-pass-842!', email='owner@example.test')


@pytest.fixture
def payload():
    room = Room.objects.create(name='Studio', capacity=20)
    band = Band.objects.create(name='Band', genre='Rock', members_count=4)
    return dict(
        room=room.pk,
        band=band.pk,
        rehearsal_date=timezone.localdate() +
        timedelta(
            days=1),
        start_time='19:00')


@pytest.fixture
def rehearsal(owner, payload):
    return Rehearsal.objects.create(
        owner=owner,
        room_id=payload['room'],
        band_id=payload['band'],
        rehearsal_date=payload['rehearsal_date'],
        start_time=time(19))
