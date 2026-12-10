from collections import defaultdict
from dataclasses import dataclass
import re
import unicodedata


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

    @classmethod
    def from_row(cls, row):
        edition, part = row["edition"], row["part"]
        if any(type(value) is not int or value <= 0 for value in (edition, part)):
            raise ValueError("议案版号及段号须为正整数")
        if any(not isinstance(row[k], str) or not row[k].strip() for k in ("motion", "subject", "answer")):
            raise ValueError("议事记录字段无效")
        return cls(row["id"], edition, row["motion"], row["subject"], row["answer"], part)

    @property
    def citation(self):
        return f"{self.source}@{self.edition}#{self.part}"


def active_notes(records):
    grouped = defaultdict(list)
    for row in records:
        if row.get("kind") != "note":
            continue
        try:
            note = Note.from_row(row)
        except (KeyError, ValueError):
            continue
        grouped[note.motion, note.part].append((note, row))
    for entries in grouped.values():
        entries.sort(key=lambda pair: (-pair[0].edition, pair[0].source))
        latest, row = entries[0]
        ties = len(entries) > 1 and entries[1][0].edition == latest.edition
        if not ties and row.get("status") == "active":
            yield latest, row
