from datetime import datetime, timezone

import pytest

from reminder.models.schema import ReminderCreate
from reminder.repositories.reminders import ReminderRepository
from reminder.services.database import Database

# Times are at 12:00 UTC so the local weekday ('localtime' in the query)
# is the same day in any timezone between UTC-11 and UTC+11.
FRIDAY = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
SATURDAY = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
SUNDAY = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
MONDAY = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def repo(tmp_path):
    db = Database(tmp_path / "test.db")
    db.run_migrations()
    yield ReminderRepository(db)
    db.close()


def add(repo, due, repeat):
    return repo.add_reminder(
        ReminderCreate(due=due, repeat=repeat, title="Standup", message="Daily meeting")
    )


@pytest.mark.parametrize("now", [FRIDAY, MONDAY], ids=["friday", "monday"])
def test_repeating_reminder_fires_on_weekdays(repo, now):
    reminder = add(repo, datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc), repeat=True)

    assert [r.id for r in repo.get_reminders_to_show(now)] == [reminder.id]


@pytest.mark.parametrize("now", [SATURDAY, SUNDAY], ids=["saturday", "sunday"])
def test_repeating_reminder_does_not_fire_on_weekends(repo, now):
    add(repo, datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc), repeat=True)

    assert repo.get_reminders_to_show(now) == []


def test_one_off_reminder_fires_on_weekend(repo):
    reminder = add(repo, datetime(2026, 12, 19, 9, 0, tzinfo=timezone.utc), repeat=False)

    assert [r.id for r in repo.get_reminders_to_show(SATURDAY)] == [reminder.id]


def test_repeating_reminder_waits_for_its_time_of_day(repo):
    add(repo, datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc), repeat=True)

    assert repo.get_reminders_to_show(FRIDAY) == []
