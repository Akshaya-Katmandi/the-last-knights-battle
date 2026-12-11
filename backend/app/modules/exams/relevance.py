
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
    "answer", "answers", "question", "questions",
    "basic", "introduction", "principles", "study",
    "working", "various", "different", "types", "system",
    "systems", "applications", "application", "concept",
    "concepts", "understanding", "analysis"
}

SUBJECT_QUALIFIERS = {
    "lab", "laboratory", "practical", "workshop",
    "theory", "tutorial", "project", "seminar"
}

GENERIC_TOPIC_WORDS = {
    "circuit", "circuits", "electrical", "electronics",
    "theorem", "theorems", "transformer", "transformers",
    "machine", "machines", "system", "systems",
    "power", "voltage", "current", "basic", "principle",
    "principles", "characteristic", "characteristics",
    "study", "working", "introduction", "applications"
}

NON_QUESTION_MARKERS = [
    "course objectives",
    "course outcomes",
    "program outcomes",
    "text books",
    "textbooks",
    "reference books",
    "references",
    "list of experiments",
    "list of experiments/demonstrations",
    "course name",
    "course code",
    "faculty in-charge",
    "faculty name",
    "laboratory manual",
    "lab manual",
    "time table",
    "timetable",
    "lab occupancy",
    "safety instructions",
    "semester scheme",
    "scheme of instruction",
    "scheme of examination",
    "co po mapping",
    "course outcome mapping"
]


def normalize(text: str) -> str:
    if not text:
        return ""

    text = text.lower()
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def get_keywords(text: str) -> set[str]:
    return {
        word
        for word in normalize(text).split()
        if len(word) > 2
        and word not in STOPWORDS
    }


def subject_qualifiers(text: str) -> set[str]:
    words = set(normalize(text).split())
    return words & SUBJECT_QUALIFIERS


def word_matches(first: str, second: str) -> bool:
    if first == second:
        return True

    if min(len(first), len(second)) >= 5:
        return SequenceMatcher(None, first, second).ratio() >= 0.90

    return False


def is_non_question_content(question: str) -> bool:
    normalized = normalize(question)

    if not normalized:
        return True

    if len(normalized) < 12:
        return True

    if len(normalized.split()) > 90:
        return True

    if any(marker in normalized for marker in NON_QUESTION_MARKERS):
        return True

    # Bibliographic references often contain publication details.
    if (
        re.search(r"\b(edition|publisher|isbn|vol)\b", normalized)
        and re.search(r"\b(19|20)\d{2}\b", normalized)
    ):
        return True

    # Course outcome codes and mapping rows are not exam questions.
    if re.search(r"\b(co|po)\s*\d+\s*\d+", normalized):
        return True

    return False


def topic_texts(topics):
    """Convert stored syllabus topics into individual searchable strings."""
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
        return [
            str(value)
            for value in topics.values()
            if value
        ]

    return [str(topics)]


def calculate_topic_score(question: str, syllabus_text: str):
    question_normalized = normalize(question)
    syllabus_normalized = normalize(syllabus_text)

    question_words = get_keywords(question)
    syllabus_words = get_keywords(syllabus_text)

    if not question_words or not syllabus_words:
        return 0.0, []

    # A one-word syllabus heading is weak evidence by itself.
    # Require a distinctive word or a multi-word phrase.
    distinctive_words = syllabus_words - GENERIC_TOPIC_WORDS

    matched_words = []

    for syllabus_word in distinctive_words:
        if any(
            word_matches(syllabus_word, question_word)
            for question_word in question_words
        ):
            matched_words.append(syllabus_word)

    # Exact multi-word phrases are stronger than isolated word overlap.
    phrase_match = (
        len(syllabus_words) >= 2
        and syllabus_normalized in question_normalized
    )

    if len(distinctive_words) == 0:
        # Generic-only topics cannot independently confirm relevance.
        if phrase_match:
            return 0.45, sorted(syllabus_words)
        return 0.0, []

    coverage = len(matched_words) / len(distinctive_words)

    # One distinctive keyword is not enough for a long topic.
    if len(matched_words) == 1 and len(distinctive_words) > 1:
        score = min(0.30, coverage)
    else:
        score = coverage * 0.75

    if phrase_match:
        score = max(score, 0.85)

    # Reward questions that contain multiple distinctive topic terms.
    if len(matched_words) >= 2:
        score += 0.15

    return round(min(score, 1.0), 3), sorted(matched_words)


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
        subject_qualifiers_set = subject_qualifiers(subject_name)

        # Never silently match a lab/practical subject to a theory subject.
        if paper_qualifiers != subject_qualifiers_set:
            continue

        sequence_score = SequenceMatcher(
            None,
            paper_name,
            subject_name
        ).ratio()

        meaningful_paper_words = get_keywords(paper_name)
        meaningful_subject_words = get_keywords(subject_name)

        if meaningful_subject_words:
            overlap = (
                len(meaningful_paper_words & meaningful_subject_words)
                / len(meaningful_subject_words)
            )
        else:
            overlap = 0.0

        # Penalize unrelated extra subject words.
        extra_words = subject_words - paper_words - SUBJECT_QUALIFIERS
        missing_words = paper_words - subject_words - SUBJECT_QUALIFIERS

        qualifier_penalty = 0.0
        if extra_words or missing_words:
            qualifier_penalty = min(
                0.25,
                0.05 * (len(extra_words) + len(missing_words))
            )

        score = max(sequence_score, overlap)
        score = max(0.0, score - qualifier_penalty)

        if score > best_score:
            best_score = score
            best_subject = subject

    return best_subject, round(best_score, 3)


def check_question_relevance(
    db: Session,
    document_id: int,
    subject_name: str,
    question: str
):
    if is_non_question_content(question):
        return {
            "status": "out_of_syllabus",
            "matched_subject": None,
            "matched_unit": None,
            "matched_topics": [],
            "score": 0,
            "reason": "This extracted text appears to be document metadata, a reference, or non-question content."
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
            "reason": "No syllabus subjects were found."
        }

    subject, subject_score = find_best_subject(
        subjects,
        subject_name
    )

    if not subject or subject_score < 0.60:
        return {
            "status": "needs_review",
            "matched_subject": None,
            "matched_unit": None,
            "matched_topics": [],
            "subject_match_score": subject_score,
            "score": 0,
            "reason": "The paper subject could not be matched confidently. Manual review is required."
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
            "reason": "No syllabus units were found for this subject."
        }

    unit_results = []

    for unit in units:
        individual_topics = topic_texts(unit.topics)

        searchable_items = []

        if unit.unit_title:
            searchable_items.append(str(unit.unit_title))

        searchable_items.extend(individual_topics)

        if not searchable_items:
            continue

        best_item_score = 0.0
        best_item_matches = []
        best_item_text = None

        for item in searchable_items:
            score, matched_words = calculate_topic_score(
                question,
                item
            )

            if score > best_item_score:
                best_item_score = score
                best_item_matches = matched_words
                best_item_text = item

        unit_results.append({
            "unit": unit.unit_number,
            "unit_title": unit.unit_title,
            "score": best_item_score,
            "matched_topic": best_item_text,
            "matched_keywords": best_item_matches
        })

    if not unit_results:
        return {
            "status": "needs_review",
            "matched_subject": subject.subject_name,
            "matched_unit": None,
            "matched_topics": [],
            "subject_match_score": subject_score,
            "score": 0,
            "reason": "No searchable topics were available in the syllabus units."
        }

    unit_results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    best_match = unit_results[0]
    best_score = best_match["score"]

    if best_score >= 0.65:
        status = "in_syllabus"
        reason = "The question has a strong match with distinctive syllabus-topic evidence."
    elif best_score >= 0.20:
        status = "needs_review"
        reason = "The question has a possible but uncertain syllabus-topic match."
    else:
        status = "out_of_syllabus"
        reason = "No meaningful match was found with the uploaded syllabus topics."

    return {
        "status": status,
        "matched_subject": subject.subject_name,
        "subject_match_score": subject_score,
        "matched_unit": (
            best_match["unit"] if status == "in_syllabus" else None
        ),
        "matched_topics": unit_results[:3],
        "score": best_score,
        "reason": reason
    }
