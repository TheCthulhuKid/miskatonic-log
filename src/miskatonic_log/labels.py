"""The commits labelled by hand that tags are measured against: their file and its sample."""

import random
from collections import defaultdict
from collections.abc import Collection, Iterable
from itertools import chain, zip_longest
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from miskatonic_log.events import Event, read_events
from miskatonic_log.tags import CommitType, type_from_subject

SAMPLE_SIZE = 60


class LabelsError(Exception):
    """The sample of commits to label cannot be drawn or written."""


class Label(BaseModel):
    """One commit and the tag given to it by hand. `type` is None until it is filled in."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    link: str = Field(min_length=1)
    title: str = Field(min_length=1)
    files: tuple[str, ...]
    type: CommitType | None = None
    area: str | None = None
    note: str = ""


def labels_file(journal: Path) -> Path:
    """Return where `journal` keeps its labels."""
    return journal / "tagging" / "labels.jsonl"


def write_labels(labels: Iterable[Label], path: Path) -> None:
    """Write labels to `path`, one JSON object per line."""
    path.write_text("".join(f"{label.model_dump_json()}\n" for label in labels), encoding="utf-8")


def read_labels(path: Path) -> list[Label]:
    """Read labels written by `write_labels`, filled in or not."""
    with path.open(encoding="utf-8") as lines:
        return [Label.model_validate_json(line) for line in lines]


def sample_commits(commits: Iterable[Event], size: int, rng: random.Random) -> list[Label]:
    """Return up to `size` of `commits` as unfilled labels, spread over the types of their subjects.

    A subject that names no type is a group like a type. Each group gives one commit in turn,
    so a rare type is not crowded out by a common one. The result is shuffled, so its order
    says nothing about a commit's type.
    """
    groups: defaultdict[CommitType | None, list[Event]] = defaultdict(list)
    for commit in commits:
        groups[type_from_subject(commit.title)].append(commit)
    for group in groups.values():
        rng.shuffle(group)
    turns = chain.from_iterable(zip_longest(*groups.values()))
    chosen = [commit for commit in turns if commit is not None][:size]
    rng.shuffle(chosen)
    return [Label(link=commit.link, title=commit.title, files=commit.files) for commit in chosen]


def write_sample(journal: Path, without: Collection[str], rng: random.Random) -> list[Label]:
    """Write the labels file of `journal` from its collected commits and return the labels.

    Commits of the repos named in `without` are left out. Raises `LabelsError` if the file
    exists, if a repo in `without` has no collected commit, or if no commit is left.
    """
    path = labels_file(journal)
    if path.exists():
        raise LabelsError(f"{path} exists and is not replaced; move it away to draw a new sample")
    commits = _collected_commits(journal)
    unknown = sorted(set(without) - {commit.repo for commit in commits})
    if unknown:
        raise LabelsError(f"no collected commit is from {', '.join(unknown)}")
    labels = sample_commits((c for c in commits if c.repo not in without), SAMPLE_SIZE, rng)
    if not labels:
        raise LabelsError(f"no commits to label: collect a week into {journal} first")
    path.parent.mkdir(exist_ok=True)
    write_labels(labels, path)
    return labels


def _collected_commits(journal: Path) -> list[Event]:
    weeks = sorted((journal / ".miskatonic-log").glob("*/events.jsonl"))
    return [event for week in weeks for event in read_events(week) if event.source == "git"]
