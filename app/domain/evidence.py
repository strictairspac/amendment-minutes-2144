from collections import defaultdict
from dataclasses import dataclass
import datetime
import re
import unicodedata


DATE_FIELDS = ("date", "service_date", "day", "weekday")

WEEKDAYS = {
    "monday": 0, "mon": 0, "tuesday": 1, "tue": 1, "tues": 1,
    "wednesday": 2, "wed": 2, "thursday": 3, "thu": 3, "thur": 3, "thurs": 3,
    "friday": 4, "fri": 4, "saturday": 5, "sat": 5, "sunday": 6, "sun": 6,
}

CN_WEEKDAYS = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6}


def _parse_day(value):
    """Return ("date", date) or ("weekday", index) for a day/date phrase, else None."""
    if not isinstance(value, str):
        return None
    text = unicodedata.normalize("NFKC", value).strip().casefold()
    if not text:
        return None
    match = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if match:
        try:
            return ("date", datetime.date(*(int(part) for part in match.groups())))
        except ValueError:
            return None
    for name in sorted(WEEKDAYS, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", text):
            return ("weekday", WEEKDAYS[name])
    match = re.search(r"(?:周|星期|礼拜)([一二三四五六日天])", text)
    if match:
        return ("weekday", CN_WEEKDAYS[match.group(1)])
    return None


def parse_day(value):
    return _parse_day(value)


def day_label(value):
    """Canonical name for a day/date phrase, or None when it cannot be read."""
    parsed = _parse_day(value)
    if parsed is None:
        return None
    kind, value = parsed
    if kind == "date":
        return value.isoformat()
    return ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")[value]


def note_date(row):
    """The row's service date, if any, as a plain string."""
    for field in DATE_FIELDS:
        value = row.get(field)
        if isinstance(value, str) and value.strip():
            return value
    for field in ("answer", "subject"):
        phrase = day_in_text(row.get(field))
        if phrase is not None:
            return phrase
    return None


def day_in_text(value):
    """The first day/date phrase mentioned in a free-text answer."""
    if not isinstance(value, str):
        return None
    for name in sorted(WEEKDAYS, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", unicodedata.normalize("NFKC", value).casefold()):
            match = re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])",
                              unicodedata.normalize("NFKC", value).casefold())
            return value[match.start():match.end()]
    match = re.search(r"(?:周|星期|礼拜)[一二三四五六日天]", value)
    return match.group() if match else None


def note_identity(row):
    """The logical note (motion, part) a record belongs to, if it is a note."""
    if not isinstance(row, dict) or row.get("kind") != "note":
        return None
    motion, part = row.get("motion"), row.get("part")
    if not isinstance(motion, str) or not motion.strip():
        return None
    if type(part) is not int or part <= 0:
        return None
    return (motion, part)


def withdrawn_identities(records):
    """Notes whose newest edition in ``records`` is withdrawn."""
    latest = {}
    for row in records:
        identity = note_identity(row)
        edition = row.get("edition")
        if identity is None or type(edition) is not int:
            continue
        latest[identity] = max(latest.get(identity, 0), edition)
    states = defaultdict(list)
    for row in records:
        identity = note_identity(row)
        if identity is None or row.get("edition") != latest.get(identity):
            continue
        states[identity].append(row.get("status"))
    return {identity for identity, values in states.items()
            if values and all(value == "withdrawn" for value in values)}


def withdrawn_documents(rows):
    """Notes whose newest stored edition is a tombstone or carries withdrawn status.

    ``rows`` pairs every current document body with its tombstone flag, so a
    logical note stays withdrawn even when an earlier edition still exists.
    """
    newest = {}
    for body, tombstone in rows:
        identity = note_identity(body)
        edition = body.get("edition") if isinstance(body, dict) else None
        if identity is None or type(edition) is not int:
            continue
        current = newest.get(identity)
        if current is None or edition > current[0]:
            newest[identity] = (edition, bool(tombstone) or body.get("status") == "withdrawn")
    return {identity for identity, (_, withdrawn) in newest.items() if withdrawn}


def day_matches(note_date, wanted):
    """Whether a note's service date falls on the day described by ``wanted``."""
    if not isinstance(note_date, str) or not note_date.strip():
        return False
    note = _parse_day(note_date)
    target = _parse_day(wanted) if isinstance(wanted, str) else wanted
    if note is None or target is None:
        return False
    kind_note, value_note = note
    kind_target, value_target = target
    if kind_note == "date" and kind_target == "date":
        return value_note == value_target
    if kind_note == "date":
        return value_note.weekday() == value_target
    if kind_target == "date":
        return value_target.weekday() == value_note
    return value_note == value_target


def words(value):
    if not isinstance(value, str) or len(value) > 200:
        raise ValueError("议题应为短文本")
    return set(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold()))


def audience(row, actor):
    names = row.get("visible_to")
    if not isinstance(names, list) or any(not isinstance(name, str) for name in names):
        return False
    return "public" in names or actor in names


@dataclass(frozen=True)
class Note:
    source: str
    edition: int
    motion: str
    subject: str
    answer: str
    part: int
    date: str | None = None

    @classmethod
    def from_row(cls, row):
        edition, part = row["edition"], row["part"]
        if any(type(value) is not int or value <= 0 for value in (edition, part)):
            raise ValueError("议案版号及段号须为正整数")
        if any(not isinstance(row[k], str) or not row[k].strip() for k in ("motion", "subject", "answer")):
            raise ValueError("议事记录字段无效")
        return cls(row["id"], edition, row["motion"], row["subject"], row["answer"], part, note_date(row))

    @property
    def citation(self):
        return f"{self.source}@{self.edition}#{self.part}"


def _entries(records):
    """Parse notes into {identity: [(note, row), ...]} preserving every edition."""
    grouped = defaultdict(list)
    for row in records:
        identity = note_identity(row)
        if identity is None:
            continue
        try:
            note = Note.from_row(row)
        except (KeyError, ValueError):
            continue
        grouped[identity].append((note, row))
    return grouped


def valid_notes(records):
    """Every active edition whose logical note has not been withdrawn."""
    grouped = _entries(records)
    withdrawn = withdrawn_identities(records)
    for identity, entries in grouped.items():
        if identity in withdrawn:
            continue
        for note, row in entries:
            if row.get("status") == "active":
                yield note, row


def latest_notes(records):
    """One current edition per logical note, newest edition first."""
    grouped = _entries(records)
    withdrawn = withdrawn_identities(records)
    for identity, entries in grouped.items():
        if identity in withdrawn:
            continue
        active = [(note, row) for note, row in entries if row.get("status") == "active"]
        if not active:
            continue
        active.sort(key=lambda pair: (-pair[0].edition, pair[0].source))
        if len(active) > 1 and active[1][0].edition == active[0][0].edition:
            continue
        yield active[0]


def active_notes(records):
    """Notes used to build replies.

    The newest edition of every logical note is always offered. Older editions
    that carry their own service date stay available as well, because a dated
    correction can leave the original appointment standing for holders of the
    earlier slip.
    """
    valid = list(valid_notes(records))
    newest = {}
    for note, row in valid:
        identity = note_identity(row)
        current = newest.get(identity)
        if current is None or note.edition > current[0].edition:
            newest[identity] = (note, row)
    seen = set()
    for identity, (note, row) in newest.items():
        seen.add(note.citation)
        yield note, row
    for note, row in valid:
        if note.date and note.citation not in seen:
            seen.add(note.citation)
            yield note, row


def citation_index(records):
    """Map every still-valid citation to its original edition."""
    index = {}
    for note, row in valid_notes(records):
        index.setdefault(note.citation, (note, row))
    return index
