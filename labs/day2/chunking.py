"""EXERCISE 1 (deck slides 6 to 8): chunk documents so a passage can be found, cited and deleted.

Each chunk is a dict with: id (unique, e.g. "policy-travel-v2#1"), doc_id, version, roles and text.
The text must begin with the document title. Split at blank lines first, then at sentences, so no
chunk is longer than max_chars (unless one sentence is). Nothing may be lost: the chunks together
contain every word of the document.
"""

import re


def chunk(doc: dict, max_chars: int = 600) -> list[dict]:
    """Split a document into retrieval chunks without dropping its text."""
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")

    title = str(doc["title"])
    text = str(doc.get("text", ""))
    doc_id = str(doc["id"])
    version = doc["version"]
    roles = list(doc.get("roles", []))

    title = title.strip()
    text = text.strip()

    # Treat blank lines as preferred boundaries.  Sentences are the next boundary.
    paragraphs = re.split(r"\n\s*\n", text) if text else []
    units: list[str] = []
    sentence_pattern = re.compile(r"(?<=[.!?])(?:\s+|$)")

    for paragraph in paragraphs:
        paragraph = " ".join(paragraph.split())
        if not paragraph:
            continue

        starts = list(sentence_pattern.finditer(paragraph))
        if not starts:
            units.append(paragraph)
            continue

        start = 0
        for match in starts:
            end = match.start()
            while end > start and paragraph[end - 1].isspace():
                end -= 1
            sentence = paragraph[start:end].strip()
            if sentence:
                units.append(sentence)
            start = match.end()
        remainder = paragraph[start:].strip()
        if remainder:
            units.append(remainder)

    # If the source has no text, the title alone still forms a valid chunk.
    if not units:
        units = [""]

    chunks_text: list[str] = []
    current = ""

    def with_title(body: str) -> str:
        return f"{title}\n{body}" if body else title

    for unit in units:
        candidate = unit if not current else f"{current} {unit}"
        if current and len(with_title(candidate)) > max_chars:
            chunks_text.append(with_title(current))
            current = unit
        else:
            current = candidate

        # A unit with no sentence boundary may itself be too long.  Split by words only
        # as a last resort; a genuine single sentence is allowed to exceed max_chars.
        if len(with_title(current)) > max_chars:
            completed_sentence = bool(re.search(r"[.!?]$", current))
            if not completed_sentence:
                words = current.split()
                current = ""
                for word in words:
                    candidate = word if not current else f"{current} {word}"
                    if current and len(with_title(candidate)) > max_chars:
                        chunks_text.append(with_title(current))
                        current = word
                    else:
                        current = candidate

    if current:
        chunks_text.append(with_title(current))

    return [
        {
            "id": f"{doc_id}#{index}",
            "doc_id": doc_id,
            "version": version,
            "roles": roles,
            "text": chunk_text,
        }
        for index, chunk_text in enumerate(chunks_text, start=1)
    ]
