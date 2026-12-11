

import re


ROMAN = r"VIII|VII|VI|IV|V|III|II|I|[1-8]"

# Supports both:
# I Year B. Tech., II Semester
# B.Tech CSE II Year I Sem.
ACADEMIC_PATTERNS = [
    re.compile(
        rf"\b(?P<year>{ROMAN})\s*Year\b.*?"
        rf"\b(?P<semester>{ROMAN})\s*Semester\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?P<year>{ROMAN})\s*Year\s+"
        rf"(?P<semester>{ROMAN})\s*Sem(?:ester)?\.?",
        re.IGNORECASE,
    ),
]

UNIT_PATTERN = re.compile(
    rf"^[ \t]*UNIT[ \t]*[-–—]?[ \t]*"
    rf"(?P<number>{ROMAN})"
    rf"[ \t]*[-–—:]?[ \t]*(?P<title>.*?)[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)

EXCLUDED_HEADINGS = {
    "COURSE OBJECTIVES",
    "COURSE OUTCOMES",
    "TEXTBOOKS",
    "TEXT BOOKS",
    "REFERENCE BOOKS",
    "REFERENCE BOOK",
    "ONLINE RESOURCES",
    "CO-PO MAPPING",
    "CO PO MAPPING",
    "L T P C",
    "L T P",
    "L T",
}


def find_academic_match(text):
    for pattern in ACADEMIC_PATTERNS:
        match = pattern.search(text)
        if match:
            return match
    return None


def is_subject_heading(line):
    heading = line.strip()

    if not heading or len(heading) < 5:
        return False

    if heading.upper() in EXCLUDED_HEADINGS:
        return False

    if heading.startswith("("):
        return False

    if heading.upper().startswith(("UNIT", "COURSE", "TEXT")):
        return False

    if not re.fullmatch(r"[A-Z][A-Z0-9 &(),./'-]*", heading):
        return False

    return True


def extract_subjects(text: str) -> list[dict]:
    subjects = []

    if not text or not text.strip():
        return subjects

    lines = text.splitlines()
    heading_records = []

    # Find academic declarations and identify the subject heading
    # immediately preceding each declaration.
    for index, line in enumerate(lines):
        academic_match = find_academic_match(line)

        if not academic_match:
            continue

        heading_index = None

        for previous_index in range(index - 1, max(-1, index - 16), -1):
            candidate = lines[previous_index].strip()

            if not candidate:
                continue

            if is_subject_heading(candidate):
                heading_index = previous_index
                break

            # Stop at another major section boundary.
            if candidate.upper().startswith(
                ("COURSE OBJECTIVES", "COURSE OUTCOMES")
            ):
                break

        if heading_index is None:
            continue

        heading_name = lines[heading_index].strip()

        # Avoid duplicate heading records.
        if heading_records and heading_records[-1]["line_index"] == heading_index:
            continue

        heading_records.append({
            "name": heading_name,
            "line_index": heading_index,
            "year": academic_match.group("year").upper(),
            "semester": academic_match.group("semester").upper(),
        })

    # Use the next verified subject heading as the section boundary.
    for index, heading in enumerate(heading_records):
        start = heading["line_index"]

        end = (
            heading_records[index + 1]["line_index"]
            if index + 1 < len(heading_records)
            else len(lines)
        )

        section = "\n".join(lines[start:end])

        subjects.append({
            "subject_name": heading["name"].title(),
            "year": heading["year"],
            "semester": heading["semester"],
            "units": extract_units(section),
        })

    return subjects


def extract_units(subject_text: str) -> list[dict]:
    units = []
    seen_numbers = set()

    matches = list(UNIT_PATTERN.finditer(subject_text))

    for index, match in enumerate(matches):
        number = match.group("number").upper()

        # Keep only the first occurrence of each unit number.
        if number in seen_numbers:
            continue

        seen_numbers.add(number)

        unit_end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(subject_text)
        )

        content = subject_text[match.end():unit_end].strip()

        stop_match = re.search(
            r"(?im)^[ \t]*(?:Course Outcomes|COs|TEXTBOOKS|"
            r"TEXT BOOKS|REFERENCE BOOKS|REFERENCE BOOK|"
            r"ONLINE RESOURCES|CO-PO MAPPING|CO PO MAPPING)\b",
            content,
        )

        if stop_match:
            content = content[:stop_match.start()].strip()

        title = match.group("title").strip()

        lecture_match = re.search(
            r"\(\s*(\d+)\s*Lectures?\s*\)",
            title,
            re.IGNORECASE,
        )

        if lecture_match:
            title = title[:lecture_match.start()].strip()

        # Some syllabi put the unit title on the next line.
        if not title:
            first_line = next(
                (line.strip() for line in content.splitlines() if line.strip()),
                "",
            )
            title = first_line[:200]

        units.append({
            "unit_number": number,
            "unit_title": title,
            "lecture_count": (
                int(lecture_match.group(1))
                if lecture_match
                else None
            ),
            "topics": content,
        })

    return units
