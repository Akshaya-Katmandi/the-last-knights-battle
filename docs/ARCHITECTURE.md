# The Last Knight's Battle
## Technical Architecture

### 1. Architecture Overview

The Last Knight's Battle uses a Modular Monolith architecture.

The backend is one application organised into independent modules. This keeps development manageable while allowing future expansion.

### 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js |
| Frontend language | TypeScript |
| Backend | Python + FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| PDF processing | PyMuPDF |
| OCR | To be selected |
| AI | LLM and embedding models |
| Testing | Pytest |

### 3. High-Level System Workflow

1. Student uploads a syllabus PDF.
2. Document processing extracts academic details, subjects, units and topics.
3. Student confirms uncertain academic information.
4. PYQ discovery searches the internal repository and public internet sources.
5. Discovered papers undergo relevance checks and duplicate detection.
6. Question extraction identifies individual questions.
7. Question analysis maps questions to syllabus topics and groups similar questions.
8. Ranking produces evidence-based important questions.
9. Student uploads a question bank.
10. Answer generation creates marks-specific and question-type-specific answers.
11. Students can export results as PDF.

### 4. Backend Modules

#### 4.1 Academics Module
Responsibilities:
- Academic profile management.
- Institution, regulation, branch and semester information.
- Syllabus structure and subject management.
- Confirmation of extracted academic details.

Academic values are stored as data, not hardcoded constants.

#### 4.2 Documents Module
Responsibilities:
- PDF uploads.
- Document metadata and storage.
- Text extraction.
- Scanned PDF detection.
- OCR integration where required.

#### 4.3 PYQ Discovery Module
Responsibilities:
- Search the internal PYQ repository.
- Discover publicly accessible papers online.
- Record original source URLs and paper metadata.
- Check regulation, subject and examination relevance.
- Detect duplicate papers.
- Track verification status.

#### 4.4 Question Analysis Module
Responsibilities:
- Extract individual questions from papers.
- Identify question boundaries and marks.
- Map questions to syllabus topics and units.
- Group semantically similar questions.
- Analyse frequency and recency.
- Rank important questions with supporting evidence.

#### 4.5 Answer Generation Module
Responsibilities:
- Process uploaded question banks.
- Identify question types.
- Match questions with syllabus and relevant material.
- Generate answers for 2, 5, 10, 15 and custom marks.
- Structure answers according to question type.
- Provide source references.

#### 4.6 Users Module
Responsibilities:
- Student registration.
- Authentication.
- User profile management.
- Ownership and access control.

### 5. PYQ Discovery Architecture

The discovery system combines two sources.

**Internal Repository**
- Stores collected question papers.
- Maintains paper metadata.
- Reuses previously verified papers.
- Supports subject and regulation-based retrieval.

**External Discovery**
- Searches public internet sources.
- Prioritises official university sources.
- Retrieves accessible documents.
- Records source URLs and discovery metadata.

**Combined Processing**
- Merge internal and external results.
- Detect duplicate documents.
- Validate paper relevance.
- Extract questions.
- Maintain provenance and verification status.

Uncertain papers must not silently enter verified analysis.

### 6. Question Analysis Pipeline

The pipeline consists of:

1. Question extraction.
2. Question segmentation.
3. Topic identification.
4. Syllabus mapping.
5. Semantic grouping.
6. Frequency calculation.
7. Recency analysis.
8. Evidence-based ranking.

Historical frequency is an indicator, not a prediction guarantee.

### 7. Answer Generation Pipeline

1. Extract questions from the question bank.
2. Identify marks and question type.
3. Match questions with syllabus topics.
4. Retrieve relevant study content.
5. Generate a structured answer.
6. Validate source references.
7. Return the answer for review and export.

Answer depth depends on marks. Answer structure depends on question type.

### 8. Data Architecture

Initial database entities:

- Users
- AcademicProfiles
- Syllabi
- Subjects
- SyllabusUnits
- SyllabusTopics
- Documents
- QuestionPapers
- PaperSources
- ExtractedQuestions
- QuestionGroups
- ImportantQuestionRankings
- QuestionBanks
- GeneratedAnswers

Relationships and constraints will be defined during database implementation.

### 9. Reliability and Security

- Keep database credentials in environment variables.
- Validate uploaded file types and sizes.
- Restrict access to user-owned documents.
- Preserve original source URLs and paper metadata.
- Detect duplicates.
- Track document processing failures.
- Avoid fabricated citations.
- Distinguish verified information from uncertain information.
- Respect external website access rules and document copyright.

### 10. Development Strategy

**Phase 1:** Syllabus processing.

**Phase 2:** Internal and external PYQ discovery.

**Phase 3:** Question extraction, syllabus mapping and importance ranking.

**Phase 4:** Question-bank processing and answer generation.

**Phase 5:** Frontend, testing and deployment.

### 11. Future Expansion

- More regulations and institutions.
- More academic branches.
- Student preparation analytics.
- Personalised revision planning.
- Study groups and collaboration.

### 12. Core Architecture Principle

**One student workflow, two PYQ sources, evidence-based question analysis and structured answer generation.**