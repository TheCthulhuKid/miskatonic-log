"""The `tags` command: the commits to label by hand, drawn from the collected weeks."""

import argparse
import random

from miskatonic_log.cli.context import Context
from miskatonic_log.labels import LabelsError, labels_file, write_sample


def register(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add `tags` and its `sample` action to the command line."""
    tags = commands.add_parser("tags", help="tag commits with their type")
    actions = tags.add_subparsers(dest="action", required=True)
    sample = actions.add_parser("sample", help="draw the commits to label by hand")
    sample.set_defaults(run=_sample)
    sample.add_argument(
        "--without",
        action="append",
        default=[],
        metavar="REPO",
        help="leave out the commits of this repo, by its folder name (can be repeated)",
    )


def _sample(context: Context) -> int:
    journal = context.config().journal
    try:
        labels = write_sample(journal, context.args.without, random.Random())
    except LabelsError as error:
        context.parser.error(str(error))
    print(f"{len(labels)} commits to label in {labels_file(journal)}")
    return 0
