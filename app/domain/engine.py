from .evidence import active_notes, audience, words


def evaluate(query, records, policy, context):
    actor = context.get("actor", "demo-viewer")
    expected_motion = query.get("motion")
    reference = query.get("followup")
    if expected_motion is not None and not isinstance(expected_motion, str):
        raise ValueError("议案号必须为文本")
    if reference is not None and not isinstance(reference, str):
        raise ValueError("追问引用须为引用字符串")
    available = [(note, row) for note, row in active_notes(records) if audience(row, actor)]
    if reference:
        prior = next((note for note, _ in available if note.citation == reference), None)
        if prior is None or expected_motion not in (None, prior.motion):
            return {"items": [], "status": "citation_unavailable"}
        expected_motion = prior.motion
    terms = words(query.get("text", ""))
    results = []
    for note, _ in available:
        if expected_motion and note.motion != expected_motion:
            continue
        overlap = terms & words(note.subject)
        if not overlap and (terms or not expected_motion):
            continue
        item = {"id": note.citation, "motion": note.motion, "answer": note.answer, "edition": note.edition,
                "source": note.source, "part": note.part, "matched_words": sorted(overlap)}
        results.append((-len(overlap), note.part, note.citation, item))
    results.sort(key=lambda row: row[:-1])
    if not expected_motion and len(results) > 1 and results[0][0] == results[1][0] and results[0][-1]["motion"] != results[1][-1]["motion"]:
        return {"items": [], "status": "ask_motion_number"}
    return {"items": [row[-1] for row in results[:policy["limit"]]], "status": "cited" if results else "no_public_evidence"}
