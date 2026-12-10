from .evidence import Note, active_notes


def apply(command, payload, records, policy, context):
    reference = payload.get("citation")
    pair = next(((note, row) for note, row in active_notes(records) if note.citation == reference), None)
    if pair is None:
        raise ValueError("原议事记录已失效")
    note, row = pair
    docket = payload.get("recorded_by")
    if not isinstance(docket, str) or not docket.startswith("MIN-"):
        raise ValueError("须提供议事会登记编号")
    if any(item.get("minutes") == docket for item in records):
        raise ValueError("登记编号已被使用")
    revised = {**row, "id": f"{note.source}-e{note.edition + 1}", "edition": note.edition + 1, "minutes": docket,
               "previous": reference}
    if any(entry["id"] == revised["id"] for entry in records):
        raise ValueError("下一条议事记录编号已存在")
    if command == "withdraw_minute":
        revised.update(status="withdrawn", answer="议事记录已撤销")
    elif command == "issue_amendment":
        answer = payload.get("answer")
        if not isinstance(answer, str) or not 5 <= len(answer.strip()) <= 600:
            raise ValueError("更正内容长度不合要求")
        revised["answer"] = answer.strip()
    else:
        raise ValueError("未知议案操作")
    new_note = Note.from_row(revised)
    return {"changes": [revised], "response": {"id": new_note.citation, "previous": reference,
            "status": revised["status"], "minutes": docket}}
