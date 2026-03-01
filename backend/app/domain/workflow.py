from __future__ import annotations

from enum import Enum
from typing import Dict, Set, Tuple


class Status(str, Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"


ALLOWED_TRANSITIONS: Dict[Status, Set[Status]] = {
    Status.TODO: {Status.IN_PROGRESS},
    Status.IN_PROGRESS: {Status.TODO, Status.DONE},
    Status.DONE: {Status.IN_PROGRESS},
}

ROLLBACK_TRANSITIONS: Set[Tuple[Status, Status]] = {
    (Status.IN_PROGRESS, Status.TODO),
    (Status.DONE, Status.IN_PROGRESS),
}


def can_transition(from_status: Status, to_status: Status) -> bool:
    return to_status in ALLOWED_TRANSITIONS.get(from_status, set())


def is_rollback_transition(from_status: Status, to_status: Status) -> bool:
    return (from_status, to_status) in ROLLBACK_TRANSITIONS
