"""Tests for the Person domain model."""

from dataclasses import FrozenInstanceError

import pytest

from app.domain.models import Person, PersonStatus


def test_new_person_starts_pending():
    person = Person(ref="demo-dev-1", display_name="Demo Developer 1")

    assert person.status == PersonStatus.PENDING
    assert person.needs_admin_review is True
    assert person.appears_in_selector is False


def test_confirmed_person_appears_in_selector():
    person = Person(ref="demo-qa-1", display_name="Demo QA 1", status=PersonStatus.CONFIRMED)

    assert person.appears_in_selector is True
    assert person.needs_admin_review is False


def test_removed_person_is_hidden_and_not_sent_back_for_review():
    person = Person(ref="demo-dev-2", display_name="Demo Developer 2", status=PersonStatus.REMOVED)

    assert person.appears_in_selector is False
    assert person.needs_admin_review is False


def test_person_cannot_be_changed_after_creation():
    person = Person(ref="demo-dev-1", display_name="Demo Developer 1")

    with pytest.raises(FrozenInstanceError):
        person.status = PersonStatus.CONFIRMED