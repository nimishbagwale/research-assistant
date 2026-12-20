def _cite(paper):
    authors = paper.get("authors") or []
    lead = authors[0].split(" ")[-1] if authors else "Unknown"
    suffix = " et al." if len(authors) > 1 or (paper.get("author_count") or 0) > 1 else ""
    return f"{paper['title']} ({lead}{suffix}, {paper.get('year') or 'n.d.'})"


def _sources(papers):
    urls = [p["url"] for p in papers if p.get("url")]
    return "\n".join(f"- {u}" for u in dict.fromkeys(urls))


def novelty(data):
    lines = [f"## Summary\n**{data['verdict_label']}.** {data['summary']}\n", "## Key Findings"]
    for item in data["closest_work"]:
        lines.append(f"- {_cite(item['paper'])}: {item['overlap']} overlap. {item['overlaps']} Differs: {item['differs']}")
    lines += [f"- Gap: {g}" for g in data["gaps"]]
    lines += [f"- Next step: {s}" for s in data["next_steps"]]
    lines += ["", "## Sources", _sources([i["paper"] for i in data["closest_work"]]), "", f"_{data['caveat']}_"]
    return "\n".join(lines)


def learning_path(data):
    lines = [f"## Summary\nA {data['count']}-paper reading path for {data['topic']}.\n", "## Key Findings"]
    for step in data["steps"]:
        lines.append(f"{step['order']}. [{step['level']}] {_cite(step['paper'])}: {step['summary']} Why now: {step['why']}")
    lines += ["", "## Sources", _sources(data["papers"])]
    return "\n".join(lines)


def explain(data):
    lines = [f"## Summary\n{data['one_line']}\n\n{data['explanation']}\n", "## Key Findings"]
    lines += [f"- {t['term']}: {t['meaning']}" for t in data["key_terms"]]
    if data["why_it_matters"]:
        lines.append(f"- Why it matters: {data['why_it_matters']}")
    lines += ["", "## Sources", _sources(data["papers"]), "", f"_Explained at {data['level']} level from the abstract of {_cite(data['paper'])}._"]
    return "\n".join(lines)


def quiz(data):
    lines = [f"## Summary\n{len(data['questions'])} questions on {_cite(data['paper'])}.\n", "## Key Findings"]
    for number, q in enumerate(data["questions"], start=1):
        lines.append(f"{number}. {q['question']} Answer: {q['options'][q['answer_index']]}. {q['explanation']}")
    lines += ["", "## Sources", _sources(data["papers"])]
    return "\n".join(lines)


def related_work(data):
    lines = [f"## Summary\n{data['paragraph']}\n", "## Key Findings"]
    lines += [f"- {r}" for r in data["references"]]
    lines += ["", "## Sources", _sources(data["cited_papers"]), "", f"_{data['note']}_"]
    return "\n".join(lines)


RENDERERS = {
    "novelty": novelty,
    "learning_path": learning_path,
    "explain": explain,
    "quiz": quiz,
    "related_work": related_work,
}
