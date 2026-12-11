
import json
import re
from difflib import SequenceMatcher

from sqlalchemy.orm import Session

from app.modules.documents.models import SyllabusSubject, SyllabusUnit


STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "of", "in",
    "on", "to", "for", "and", "or", "with", "by", "from",
    "what", "why", "how", "when", "where", "which", "who",
    "explain", "define", "describe", "discuss", "state",
    "write", "derive", "show", "prove", "calculate", "find",
    "draw", "illustrate", "compare", "differentiate", "give",
    "list", "mention", "using", "following", "about",
    "briefly", "short", "note", "notes", "detail", "details",
    "answer", "answers", "question", "questions", "basic",
    "introduction", "principles", "study", "working",
    "various", "different", "types", "system", "systems",
    "applications", "application", "concept", "concepts",
    "understanding", "analysis", "each", "unit", "units",
    "marks", "compulsory", "following", "one", "any",
    "neat", "diagram", "example", "examples",
}

SUBJECT_QUALIFIERS = {
    "lab", "laboratory", "practical", "workshop",
    "theory", "tutorial", "project", "seminar",
}

NON_QUESTION_MARKERS = [
    "course objectives", "course outcomes", "program outcomes",
    "text books", "textbooks", "reference books", "references",
    "list of experiments", "list of experiments/demonstrations",
    "course name", "course code", "faculty in-charge",
    "faculty name", "laboratory manual", "lab manual",
    "time table", "timetable", "lab occupancy",
    "safety instructions", "semester scheme",
    "scheme of instruction", "scheme of examination",
    "co po mapping", "course outcome mapping",
]

# These are deliberate concept equivalences, not loose keyword matches.
# A concept is only considered matched when its question-side and
# syllabus-side expressions are both present.
CONCEPT_ALIASES = {
    "circuit_elements": {
        "question": [
            "passive elements", "circuit elements",
            "resistance inductance capacitance",
        ],
        "syllabus": [
            "r l c", "r l and c", "resistor inductor capacitor",
            "electrical circuit elements",
        ],
    },
    "inductance": {
        "question": [
            "self inductance", "mutual inductance",
            "coefficient of self induction",
        ],
        "syllabus": [
            "inductance", "inductor", "l element",
            "r l c", "r l and c",
        ],
    },
    "rms": {
        "question": ["rms value", "root mean square"],
        "syllabus": ["rms values", "rms value", "root mean square"],
    },
    "mesh_analysis": {
        "question": ["mesh analysis", "loop analysis"],
        "syllabus": ["mesh analysis", "mesh and node", "mesh"],
    },
    "source_characteristics": {
        "question": [
            "ideal sources", "ideal voltage source",
            "ideal current source", "v i characteristics",
        ],
        "syllabus": [
            "voltage and current sources", "voltage source",
            "current source",
        ],
    },
    "phasors": {
        "question": ["phasor diagram", "phasor representation"],
        "syllabus": ["phasor representation", "phasor"],
    },
    "ac_power": {
        "question": [
            "real power", "active power", "reactive power",
            "apparent power", "power factor",
        ],
        "syllabus": [
            "real power", "reactive power", "apparent power",
            "power factor",
        ],
    },
    "transformer_regulation": {
        "question": [
            "regulation of transformer", "transformer regulation",
            "voltage regulation of transformer",
        ],
        "syllabus": [
            "transformer regulation", "regulation and efficiency",
            "regulation of transformer",
        ],
    },
    "transformer": {
        "question": [
            "auto transformer", "autotransformer",
            "equivalent circuit of transformer",
            "transformer on no load",
        ],
        "syllabus": [
            "auto transformer", "autotransformer",
            "equivalent circuit", "transformer",
        ],
    },
    "dc_machine": {
        "question": [
            "dc machine", "dc generator", "dc motor",
            "direct current generator", "direct current motor",
            "compound generator",
        ],
        "syllabus": [
            "dc machine", "dc shunt machine",
            "dc generator", "dc motor",
        ],
    },
    "rotating_field": {
        "question": [
            "rotating magnetic field", "rotating magnetic fields",
        ],
        "syllabus": ["generation of rotating magnetic field"],
    },
    "induction_motor": {
        "question": [
            "induction motor", "three phase induction motor",
            "3 phase induction motor",
        ],
        "syllabus": [
            "three phase induction motor", "induction motor",
        ],
    },
    "torque_slip": {
        "question": [
            "torque speed characteristics", "torque slip characteristics",
            "torque speed", "torque slip",
        ],
        "syllabus": [
            "torque slip characteristics", "torque speed characteristics",
        ],
    },
    "synchronous_machine": {
        "question": [
            "synchronous machine", "permanent magnet synchronous machine",
            "pmsm",
        ],
        "syllabus": [
            "permanent magnet synchronous machine", "pmsm",
        ],
    },
}


def normalize(text: str) -> str:
    if not text:
        return ""
    text = str(text).lower()
    text = text.replace("&", " and ")
    text = text.replace("–", "-").replace("—", "-")
    text = re.sub(r"[^a-z0-9\s=.-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def get_keywords(text: str) -> set[str]:
    return {
        word
        for word in normalize(text).split()
        if len(word) > 2 and word not in STOPWORDS
    }


def subject_qualifiers(text: str) -> set[str]:
    return set(normalize(text).split()) & SUBJECT_QUALIFIERS


def topic_texts(topics):
    if not topics:
        return []

    if isinstance(topics, str):
        try:
            parsed = json.loads(topics)
            if isinstance(parsed, list):
                return [str(item) for item in parsed if item]
        except (json.JSONDecodeError, TypeError):
            pass

        parts = re.split(r"[\n;]+", topics)
        return [part.strip() for part in parts if part.strip()]

    if isinstance(topics, list):
        return [str(item) for item in topics if item]

    if isinstance(topics, dict):
        return [str(value) for value in topics.values() if value]

    return [str(topics)]


def contains_phrase(text: str, phrase: str) -> bool:
    text = normalize(text)
    phrase = normalize(phrase)
    if not text or not phrase:
        return False
    return bool(
        re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text)
    )


def is_non_question_content(question: str) -> bool:
    normalized = normalize(question)

    if not normalized or len(normalized) < 12:
        return True

    if any(marker in normalized for marker in NON_QUESTION_MARKERS):
        return True

    if re.search(r"\b(edition|publisher|isbn|vol)\b", normalized):
        if re.search(r"\b(19|20)\d{2}\b", normalized):
            return True

    if re.search(r"\b(co|po)\s*\d+\s*\d+", normalized):
        return True

    if re.fullmatch(
        r"\d+\s+question\s+\d+\s+is\s+compulsory",
        normalized,
    ):
        return True

    return False


def matched_concepts(question: str, syllabus_text: str) -> list[str]:
    q = normalize(question)
    s = normalize(syllabus_text)
    matches = []

    for concept, expressions in CONCEPT_ALIASES.items():
        question_match = any(
            contains_phrase(q, phrase)
            for phrase in expressions["question"]
        )
        syllabus_match = any(
            contains_phrase(s, phrase)
            for phrase in expressions["syllabus"]
        )

        if question_match and syllabus_match:
            matches.append(concept)

    return matches


def calculate_topic_score(question: str, syllabus_text: str):
    q = normalize(question)
    s = normalize(syllabus_text)

    if not q or not s:
        return 0.0, []

    concepts = matched_concepts(question, syllabus_text)

    # Explicit concept equivalence is stronger than generic word overlap.
    if concepts:
        return 0.85, concepts

    q_words = get_keywords(question)
    s_words = get_keywords(syllabus_text)

    if not q_words or not s_words:
        return 0.0, []

    # Ignore generic words that cannot establish a technical match.
    generic = {
        "electrical", "electronics", "circuit", "circuits",
        "system", "systems", "power", "voltage", "current",
        "machine", "machines", "principle", "principles",
        "working", "application", "applications",
        "characteristic", "characteristics", "three", "phase",
    }

    q_specific = q_words - generic
    s_specific = s_words - generic

    if not q_specific or not s_specific:
        return 0.0, []

    overlap = q_specific & s_specific

    # Fuzzy matching is limited to longer technical terms.
    fuzzy = set()
    for syllabus_word in s_specific - overlap:
        for question_word in q_specific:
            if min(len(syllabus_word), len(question_word)) >= 6:
                if SequenceMatcher(
                    None, syllabus_word, question_word
                ).ratio() >= 0.92:
                    fuzzy.add(syllabus_word)
                    break

    matches = sorted(overlap | fuzzy)

    if not matches:
        return 0.0, []

    # One shared word is not sufficient to establish relevance.
    if len(matches) == 1:
        return 0.20, matches

    coverage = len(matches) / max(1, len(s_specific))
    score = min(0.60, 0.25 + coverage * 0.35)

    return round(score, 3), matches


def find_best_subject(subjects, paper_subject):
    paper_name = normalize(paper_subject)

    if not paper_name:
        return None, 0.0

    paper_words = set(paper_name.split())
    paper_qualifiers = subject_qualifiers(paper_name)

    best_subject = None
    best_score = 0.0

    for subject in subjects:
        subject_name = normalize(subject.subject_name)

        if not subject_name:
            continue

        subject_words = set(subject_name.split())
        qualifiers = subject_qualifiers(subject_name)

        # Do not mix a laboratory subject with its theory subject.
        if paper_qualifiers != qualifiers:
            continue

        sequence_score = SequenceMatcher(
            None, paper_name, subject_name
        ).ratio()

        paper_meaningful = get_keywords(paper_name)
        subject_meaningful = get_keywords(subject_name)

        overlap = (
            len(paper_meaningful & subject_meaningful)
            / len(subject_meaningful)
            if subject_meaningful else 0.0
        )

        extra = subject_words - paper_words - SUBJECT_QUALIFIERS
        missing = paper_words - subject_words - SUBJECT_QUALIFIERS
        penalty = min(0.25, 0.05 * (len(extra) + len(missing)))

        score = max(sequence_score, overlap) - penalty

        if score > best_score:
            best_score = score
            best_subject = subject

    return best_subject, round(max(0.0, best_score), 3)


def check_question_relevance(
    db: Session,
    document_id: int,
    subject_name: str,
    question: str,
):
    if is_non_question_content(question):
        return {
            "status": "out_of_syllabus",
            "matched_subject": None,
            "matched_unit": None,
            "matched_topics": [],
            "score": 0,
            "reason": "This appears to be document metadata or non-question content.",
        }

    subjects = db.query(SyllabusSubject).filter(
        SyllabusSubject.document_id == document_id
    ).all()

    if not subjects:
        return {
            "status": "needs_review",
            "matched_subject": None,
            "matched_unit": None,
            "matched_topics": [],
            "score": 0,
            "reason": "No syllabus subjects were found.",
        }

    subject, subject_score = find_best_subject(subjects, subject_name)

    if not subject or subject_score < 0.60:
        return {
            "status": "needs_review",
            "matched_subject": None,
            "matched_unit": None,
            "matched_topics": [],
            "subject_match_score": subject_score,
            "score": 0,
            "reason": "The paper subject could not be matched confidently.",
        }

    units = db.query(SyllabusUnit).filter(
        SyllabusUnit.subject_id == subject.id
    ).all()

    if not units:
        return {
            "status": "needs_review",
            "matched_subject": subject.subject_name,
            "matched_unit": None,
            "matched_topics": [],
            "subject_match_score": subject_score,
            "score": 0,
            "reason": "No syllabus units were found.",
        }

    unit_results = []

    for unit in units:
        items = []

        if unit.unit_title:
            items.append(str(unit.unit_title))

        items.extend(topic_texts(unit.topics))

        best_score = 0.0
        best_matches = []
        best_text = None

        for item in items:
            score, matches = calculate_topic_score(question, item)

            if score > best_score:
                best_score = score
                best_matches = matches
                best_text = item

        unit_results.append({
            "unit": unit.unit_number,
            "unit_title": unit.unit_title,
            "score": best_score,
            "matched_topic": best_text,
            "matched_keywords": best_matches,
        })

    unit_results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    if not unit_results:
        status = "needs_review"
        best_score = 0.0
        reason = "No searchable syllabus topics were available."
        matched_unit = None
    else:
        best = unit_results[0]
        best_score = best["score"]

        if best_score >= 0.80:
            status = "in_syllabus"
            reason = "A specific technical concept matches the syllabus."
            matched_unit = best["unit"]
        elif best_score >= 0.20:
            status = "needs_review"
            reason = "A partial or uncertain topic match requires human review."
            matched_unit = None
        else:
            status = "out_of_syllabus"
            reason = "No meaningful technical-topic match was found."
            matched_unit = None

    return {
        "status": status,
        "matched_subject": subject.subject_name,
        "subject_match_score": subject_score,
        "matched_unit": matched_unit,
        "matched_topics": unit_results[:3],
        "score": best_score,
        "reason": reason,
    }
