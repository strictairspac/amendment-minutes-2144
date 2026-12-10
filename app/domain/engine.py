from .evidence import active_notes, audience, citation_index, day_in_text, day_matches, note_date, words

DAY_FIELDS = ("day", "date", "service_date", "weekday")


def _day_value(query):
    for field in DAY_FIELDS:
        if field in query:
            value = query[field]
            if value is not None and not isinstance(value, str):
                raise ValueError("办理日期须为文本")
            if isinstance(value, str) and value.strip():
                return value
    return day_in_text(query.get("text", ""))


def _topic_words(text):
    """Subject words with any day phrase removed, so a call can name just a day."""
    vocabulary = words(text)
    return {word for word in vocabulary if day_in_text(word) != word}


def _item(note, overlap):
    return {"id": note.citation, "motion": note.motion, "answer": note.answer, "edition": note.edition,
            "source": note.source, "part": note.part, "date": note.date, "service_date": note.date,
            "matched_words": sorted(overlap)}


def evaluate(query, records, policy, context):
    actor = context.get("actor", "demo-viewer")
    expected_motion = query.get("motion")
    reference = query.get("followup")
    if expected_motion is not None and not isinstance(expected_motion, str):
        raise ValueError("议案号必须为文本")
    if reference is not None and not isinstance(reference, str):
        raise ValueError("追问引用须为引用字符串")
    available = [(note, row) for note, row in active_notes(records) if audience(row, actor)]
    cited = None
    if reference:
        pair = citation_index(records).get(reference)
        if pair is None or not audience(pair[1], actor) or expected_motion not in (None, pair[0].motion):
            return {"items": [], "status": "citation_unavailable"}
        cited = pair[0]
        expected_motion = cited.motion
    terms = _topic_words(query.get("text", ""))
    wanted_day = _day_value(query)
    if wanted_day is not None and day_in_text(wanted_day) is None:
        raise ValueError("办理日期无法识别")
    if cited is not None and not terms and wanted_day is None:
        return {"items": [_item(cited, set())], "status": "cited"}
    results = []
    for note, _ in available:
        if expected_motion and note.motion != expected_motion:
            continue
        if wanted_day is not None and not day_matches(note.date, wanted_day):
            continue
        overlap = terms & words(note.subject)
        if not overlap and (terms or not expected_motion) and wanted_day is None:
            continue
        results.append((-len(overlap), note.part, note.citation, _item(note, overlap)))
    results.sort(key=lambda row: row[:-1])
    if not expected_motion and len(results) > 1 and results[0][0] == results[1][0] and results[0][-1]["motion"] != results[1][-1]["motion"]:
        return {"items": [], "status": "ask_motion_number"}
    return {"items": [row[-1] for row in results[:policy["limit"]]], "status": "cited" if results else "no_public_evidence"}
