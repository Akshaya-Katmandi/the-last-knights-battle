# The Last Knight's Battle
## Product Requirements Document (PRD)

### 1. Product Overview

The Last Knight's Battle is an AI-powered exam preparation system that helps university students identify important examination questions and generate structured, exam-ready answers.

The student uploads their syllabus. The system analyses it, discovers relevant Previous Year Question Papers (PYQs) using both its own repository and publicly accessible internet sources, and generates evidence-based important questions.

The student can then upload a question bank to generate answers based on marks and question type.

### 2. Problem Statement

Students often spend considerable time:
- Searching for previous examination papers.
- Identifying repeated and important questions.
- Mapping questions to syllabus units.
- Understanding how to structure answers for different marks.
- Preparing answers from multiple study resources.

The product aims to bring these activities into one connected workflow.

### 3. Target Users

- University students preparing for semester examinations.
- Initially focused on JNTU R25 and CSE.
- Designed to support other regulations, branches and institutions in the future.

Academic details must be extracted from documents where possible and confirmed by students when uncertain. Values must not be hardcoded as fixed university or branch options.

### 4. Core User Workflow

#### Step 1: Syllabus Upload
The student uploads their syllabus PDF.

The system:
- Extracts academic information.
- Identifies subjects, subject codes, units and topics.
- Allows the student to confirm uncertain information.

#### Step 2: PYQ Discovery
The system discovers relevant previous question papers through two sources:

1. Internal PYQ repository.
2. Publicly accessible internet sources.

It then:
- Checks regulation and subject relevance.
- Extracts questions from discovered papers.
- Identifies duplicate papers.
- Records paper dates and source information.
- Flags uncertain matches.

#### Step 3: Important Question Analysis
The system:
- Maps extracted questions to syllabus topics and units.
- Groups semantically similar questions.
- Identifies repeated questions and recurring concepts.
- Analyses historical frequency and recency.
- Ranks important questions using transparent evidence.

The system must not claim to predict the exact future examination paper.

#### Step 4: Question Bank Upload
The student uploads a question bank.

The system:
- Extracts individual questions.
- Matches questions with the syllabus and important-question analysis.
- Identifies question types.
- Determines marks where available.

#### Step 5: Answer Generation
The system generates structured answers for:
- 2 marks
- 5 marks
- 10 marks
- 15 marks
- Custom marks

Answer structure must depend on both marks and question type.

Examples include definitions, comparisons, explanations, diagrams, derivations and problem-solving.

Answers should distinguish course-material evidence from additional external knowledge and provide available source references.

#### Step 6: Export
Students can export their generated important questions and answer bank as PDF documents.

### 5. Core Modules

1. Academic and Syllabus Processing
2. Document Management
3. PYQ Discovery
4. Question Extraction and Analysis
5. Important Question Ranking
6. Answer Generation
7. PDF Export

### 6. Technology Stack

- Frontend: Next.js and TypeScript
- Backend: Python and FastAPI
- Database: PostgreSQL
- Database ORM: SQLAlchemy
- PDF Processing: PyMuPDF
- OCR: To be selected based on scanned-document requirements
- AI: Existing LLM and embedding models
- Testing: Pytest

### 7. Accuracy and Reliability Requirements

- Never fabricate PYQs or source references.
- Verify paper relevance before including it in analysis.
- Show the number of papers actually analysed.
- Display source information for discovered papers.
- Clearly distinguish verified and uncertain matches.
- Do not describe historical frequency as a guarantee of future questions.
- Identify when syllabus or paper content cannot be extracted reliably.
- Do not generate unsupported claims about examination patterns.

### 8. MVP Scope

The first release will focus on:

1. Syllabus PDF upload and extraction.
2. Automatic PYQ discovery from internal and external sources.
3. Question extraction and syllabus mapping.
4. Unit-wise important question generation.
5. Question bank upload.
6. Mark-wise and question-type-specific answer generation.
7. PDF export.

### 9. Future Enhancements

- Student accounts and saved preparation history.
- Preparation progress tracking.
- Personalised revision planning.
- Weak-topic identification.
- Study groups and collaboration.
- Additional branches, regulations and institutions.

### 10. Product Principle

**The student provides the syllabus. The system discovers, analyses, organises and prepares the study material.**

Evidence before prediction. Source-backed answers before unsupported AI generation.