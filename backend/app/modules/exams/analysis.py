
from difflib import SequenceMatcher

from sqlalchemy.orm import Session

from .models import QuestionPaper
from .extractions import PaperExtraction
from .relevance import check_question_relevance


SIMILARITY_THRESHOLD = 0.86


def normalize_question(text: str) -> str:
    import re

    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def questions_are_similar(first: str, second: str) -> bool:
    first_normalized = normalize_question(first)
    second_normalized = normalize_question(second)

    if not first_normalized or not second_normalized:
        return False

    if first_normalized == second_normalized:
        return True

    return (
        SequenceMatcher(
            None,
            first_normalized,
            second_normalized
        ).ratio() >= SIMILARITY_THRESHOLD
    )


def analyse_important_questions(
    db: Session,
    document_id: int
):
    # Only explicitly approved papers are eligible for analysis.
    verified_papers = db.query(QuestionPaper).filter(
        QuestionPaper.document_id == document_id,
        QuestionPaper.verification_status == "verified"
    ).all()

    question_groups = {}
    analysed_papers = 0
    total_questions = 0
    syllabus_matched_questions = 0
    questions_needing_review = 0
    out_of_syllabus_questions = 0

    for paper in verified_papers:
        extraction = db.query(PaperExtraction).filter(
            PaperExtraction.paper_id == paper.id
        ).first()

        if not extraction:
            continue

        if extraction.extraction_status != "completed":
            continue

        if extraction.relevance_status != "approved":
            continue

        analysed_papers += 1

        extracted_questions = extraction.extracted_questions or []

        for item in extracted_questions:
            if isinstance(item, dict):
                question_text = (
                    item.get("question")
                    or item.get("text")
                    or item.get("content")
                    or ""
                )
                question_number = item.get("question_number")
            else:
                question_text = str(item)
                question_number = None

            question_text = question_text.strip()

            if not question_text:
                continue

            total_questions += 1

            relevance = check_question_relevance(
                db=db,
                document_id=document_id,
                subject_name=paper.subject_name,
                question=question_text
            )

            status = relevance.get("status", "needs_review")

            if status == "in_syllabus":
                syllabus_matched_questions += 1
            elif status == "needs_review":
                questions_needing_review += 1
            else:
                out_of_syllabus_questions += 1
                continue

            # Uncertain matches are reported but not ranked as important.
            if status != "in_syllabus":
                continue

            subject_name = relevance.get("matched_subject")

            if not subject_name:
                continue

            subject_key = subject_name.lower().strip()

            if subject_key not in question_groups:
                question_groups[subject_key] = {
                    "subject": subject_name,
                    "questions": []
                }

            groups = question_groups[subject_key]["questions"]

            matching_group = None

            for group in groups:
                if questions_are_similar(
                    question_text,
                    group["question"]
                ):
                    matching_group = group
                    break

            if matching_group is None:
                matching_group = {
                    "question": question_text,
                    "units": set(),
                    "matched_topics": set(),
                    "paper_ids": set(),
                    "source_papers": {},
                    "relevance_scores": [],
                    "occurrences": 0
                }
                groups.append(matching_group)

            matching_group["occurrences"] += 1
            matching_group["paper_ids"].add(paper.id)

            score = relevance.get("score", 0)
            matching_group["relevance_scores"].append(float(score))

            matched_unit = relevance.get("matched_unit")

            if matched_unit is not None:
                matching_group["units"].add(str(matched_unit))

            for topic in relevance.get("matched_topics", []):
                if (
                    isinstance(topic, dict)
                    and topic.get("score", 0) > 0
                    and topic.get("matched_topic")
                ):
                    matching_group["matched_topics"].add(
                        topic["matched_topic"]
                    )

            matching_group["source_papers"][paper.id] = {
                "paper_id": paper.id,
                "title": paper.title,
                "source_url": paper.source_url,
                "source_domain": paper.source_domain
            }

    subject_results = []

    for subject_data in question_groups.values():
        ranked_questions = []

        for group in subject_data["questions"]:
            frequency = len(group["paper_ids"])

            if frequency == 0:
                continue

            average_relevance = (
                sum(group["relevance_scores"])
                / len(group["relevance_scores"])
                if group["relevance_scores"]
                else 0
            )

            ranked_questions.append({
                "question": group["question"],
                "unit": sorted(group["units"]),
                "matched_topics": sorted(group["matched_topics"]),
                "relevance_score": round(average_relevance, 3),
                "frequency": frequency,
                "occurrences": group["occurrences"],
                "paper_ids": sorted(group["paper_ids"]),
                "source_papers": list(
                    group["source_papers"].values()
                )
            })

        # Frequency across distinct approved papers is the primary signal.
        ranked_questions.sort(
            key=lambda item: (
                item["frequency"],
                item["occurrences"],
                item["relevance_score"]
            ),
            reverse=True
        )

        for rank, question in enumerate(ranked_questions, start=1):
            question["rank"] = rank

        if ranked_questions:
            subject_results.append({
                "subject": subject_data["subject"],
                "important_questions_count": len(ranked_questions),
                "important_questions": ranked_questions
            })

    subject_results.sort(
        key=lambda item: item["important_questions_count"],
        reverse=True
    )

    return {
        "document_id": document_id,
        "verified_papers": len(verified_papers),
        "analysed_papers": analysed_papers,
        "total_extracted_questions": total_questions,
        "syllabus_matched_questions": syllabus_matched_questions,
        "questions_needing_review": questions_needing_review,
        "out_of_syllabus_questions": out_of_syllabus_questions,
        "subjects_analysed": len(subject_results),
        "subjects": subject_results,
        "message": (
            "Analysis uses only human-approved papers and completed "
            "approved extractions. Question frequency counts distinct "
            "approved papers, not duplicate occurrences within one paper. "
            "Rankings are historical signals, not exam predictions."
        )
    }
