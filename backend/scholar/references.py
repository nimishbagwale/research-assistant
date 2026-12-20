import re

CITATION_MARKER = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def split_name(name, source=""):
    name = " ".join((name or "").split())
    if not name:
        return "", []
    if source == "pubmed":
        parts = name.rsplit(" ", 1)
        if len(parts) == 2 and parts[1].isalpha() and parts[1].isupper() and len(parts[1]) <= 3:
            return parts[0], list(parts[1])
        return name, []
    if "," in name:
        last, first = (part.strip() for part in name.split(",", 1))
    else:
        tokens = name.split(" ")
        last, first = tokens[-1], " ".join(tokens[:-1])
    initials = [token[0].upper() for token in re.split(r"[\s\-]+", first) if token and token[0].isalpha()]
    return last, initials


def _people(paper):
    return [split_name(author, paper.get("source", "")) for author in paper.get("authors") or [] if author]


def _truncated(paper):
    return (paper.get("author_count") or 0) > len(paper.get("authors") or [])


def _apa_author(last, initials):
    return f"{last}, {' '.join(i + '.' for i in initials)}".strip().rstrip(",")


def _ieee_author(last, initials):
    return f"{' '.join(i + '.' for i in initials)} {last}".strip()


def _link(paper):
    return f"https://doi.org/{paper['doi']}" if paper.get("doi") else paper.get("url", "")


def _title(paper):
    return (paper.get("title") or "").strip().rstrip(".")


def _join_apa(names, truncated):
    if not names:
        return ""
    if truncated:
        return ", ".join(names) + ", et al."
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]}, & {names[1]}"
    return ", ".join(names[:-1]) + f", & {names[-1]}"


def _join_ieee(names, truncated):
    if not names:
        return ""
    if truncated or len(names) > 6:
        return f"{names[0]} et al."
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def apa_reference(paper):
    people = _people(paper)
    authors = _join_apa([_apa_author(l, i) for l, i in people], _truncated(paper))
    year = paper.get("year") or "n.d."
    venue = f" *{paper['venue']}*." if paper.get("venue") else ""
    link = f" {_link(paper)}" if _link(paper) else ""
    lead = f"{authors} " if authors else ""
    return f"{lead}({year}). {_title(paper)}.{venue}{link}".strip()


def ieee_reference(paper):
    people = _people(paper)
    authors = _join_ieee([_ieee_author(l, i) for l, i in people], _truncated(paper))
    lead = f"{authors}, " if authors else ""
    venue = f" *{paper['venue']}*," if paper.get("venue") else ""
    year = f" {paper['year']}." if paper.get("year") else ""
    if paper.get("doi"):
        tail = f" doi: {paper['doi']}."
    elif paper.get("url"):
        tail = f" [Online]. Available: {paper['url']}"
    else:
        tail = ""
    return f'{lead}"{_title(paper)},"{venue}{year}{tail}'.replace(",,", ",").strip()


def apa_citation(paper):
    people = _people(paper)
    year = paper.get("year") or "n.d."
    if not people:
        return f"{_title(paper)[:40]}, {year}"
    if len(people) == 1 and not _truncated(paper):
        return f"{people[0][0]}, {year}"
    if len(people) == 2 and not _truncated(paper):
        return f"{people[0][0]} & {people[1][0]}, {year}"
    return f"{people[0][0]} et al., {year}"


def markers_in(text, size):
    found = []
    for match in CITATION_MARKER.finditer(text):
        for part in match.group(1).split(","):
            number = int(part)
            if 1 <= number <= size and number not in found:
                found.append(number)
    return found


def format_text_and_references(text, papers, style):
    cited = markers_in(text, len(papers))

    def rewrite(match, replacer):
        numbers = []
        for part in match.group(1).split(","):
            number = int(part)
            if 1 <= number <= len(papers):
                numbers.append(number)
        return replacer(numbers) if numbers else ""

    if style == "ieee":
        order = {number: index for index, number in enumerate(cited, start=1)}
        body = CITATION_MARKER.sub(
            lambda m: rewrite(m, lambda nums: ", ".join(f"[{order[n]}]" for n in nums)), text
        )
        references = [f"[{order[n]}] {ieee_reference(papers[n - 1])}" for n in cited]
    else:
        body = CITATION_MARKER.sub(
            lambda m: rewrite(
                m,
                lambda nums: "(" + "; ".join(sorted({apa_citation(papers[n - 1]) for n in nums})) + ")",
            ),
            text,
        )
        references = sorted((apa_reference(papers[n - 1]) for n in cited), key=lambda r: r.lower())
    body = re.sub(r"\s+([.,;])", r"\1", body)
    body = re.sub(r"\s{2,}", " ", body).strip()
    return body, references, cited
