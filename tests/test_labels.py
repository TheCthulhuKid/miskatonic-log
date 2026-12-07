import random
from datetime import UTC, datetime

import pytest

from miskatonic_log.events import Event, write_events
from miskatonic_log.labels import (
    Label,
    LabelsError,
    labels_file,
    read_labels,
    sample_commits,
    write_labels,
    write_sample,
)
from miskatonic_log.tags import CommitType, type_from_subject


def commit(title: str, number: int = 0) -> Event:
    time = datetime(2026, 11, 17, tzinfo=UTC)
    link = f"kult@{number:07x}"
    return Event(time=time, source="git", repo="kult", title=title, body="", link=link)


def test_labels_are_read_back_as_written(tmp_path):
    labels = [
        Label(link="kult@57bfef1", title="fix: keep the seed", files=("dice.py",)),
        Label(link="kult@0a1b2c3", title="Tidy up", files=(), type=CommitType.CHORE, note="guess"),
    ]
    write_labels(labels, tmp_path / "labels.jsonl")
    assert read_labels(tmp_path / "labels.jsonl") == labels


def test_the_sample_covers_every_type():
    rare = [commit(f"{kind}: change", number) for number, kind in enumerate(CommitType)]
    common = [commit("feat: add a thing", number) for number in range(10, 40)]
    sample = sample_commits([*common, *rare, commit("Tidy up", 99)], 10, random.Random(0))
    assert len(sample) == 10
    assert {type_from_subject(label.title) for label in sample} == {*CommitType, None}


def test_a_started_labels_file_is_not_replaced(tmp_path):
    folder = tmp_path / ".miskatonic-log" / "2026-W47"
    folder.mkdir(parents=True)
    write_events([commit("fix: keep the seed")], folder / "events.jsonl")
    write_sample(tmp_path, (), random.Random(0))
    started = labels_file(tmp_path).read_text()
    with pytest.raises(LabelsError):
        write_sample(tmp_path, (), random.Random(0))
    assert labels_file(tmp_path).read_text() == started
