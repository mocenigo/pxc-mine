"""Text enums (docs/plan/codequalitaet.md, Q7). The values are the texts as before ("waiting", "done" ...): they are
compared with plain texts, written to queue.json and shown in the window unchanged.

`StrEnum` here is our own base class: enum.StrEnum exists only from Python 3.11, we allow 3.10, and a plain
`class X(str, Enum)` formats as "X.DONE" in str() and f-strings since 3.12 (before: "done"). Replace it by
enum.StrEnum when the minimum version is 3.11."""

from enum import Enum


class StrEnum(str, Enum):
    """An Enum whose members are texts: == and hash like the text, str() and format() give the text."""

    def __str__(self) -> str:
        return str.__str__(self)

    def __format__(self, format_spec: str) -> str:
        return str.__format__(self, format_spec)


class JobStatus(StrEnum):
    """A job of the queue (and a variant row of a Fill / Remove run, which has the same life)."""

    WAITING = "waiting"
    RUNNING = "running"
    PAUSED = "paused"
    DONE = "done"
    ERROR = "error"
    CANCELLED = "cancelled"


class BatchState(StrEnum):
    """A batch: the pictures are collected (PREPARING), it runs, a dry run waits for confirm() / discard() (CONFIRM)."""

    PREPARING = "preparing"
    RUNNING = "running"
    CONFIRM = "confirm"
    DONE = "done"
    CANCELLED = "cancelled"
