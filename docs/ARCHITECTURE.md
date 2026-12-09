# The Last Knight's Battle — Technical Architecture

## 1. Project Overview

The Last Knight's Battle is an AI-powered university exam preparation platform focused initially on JNTU R25 CSE.

The platform will help students understand study materials, generate exam-ready answers, analyze previous question papers, and prepare efficiently for examinations.

The architecture will be designed to support additional branches and university-specific academic variations in the future.

## 2. Architecture Style

**Selected Architecture: Modular Monolith**

The application will initially use a single backend application organized into independent functional modules.

Each module will have a clearly defined responsibility while sharing the same application and deployment environment.

This approach keeps development and maintenance manageable while allowing future expansion into microservices if genuinely required.

## 3. Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Frontend | Next.js | User interface |
| Frontend language | TypeScript | Type-safe frontend development |
| Backend | Python | Application and AI logic |
| Backend framework | FastAPI | API development |
| Database | PostgreSQL | Structured data storage |
| Vector search | pgvector | Semantic document retrieval |
| PDF processing | PyMuPDF | PDF text extraction |
| Testing | Pytest | Backend testing |

## 4. High-Level Architecture

The system consists of the following layers:

### 4.1 Frontend Layer

Built using Next.js and TypeScript.

Responsibilities:
- Student dashboard
- User authentication screens
- Academic selection
- PDF uploads
- Question and answer interface
- Exam preparation tools

### 4.2 Backend Layer

Built using Python and FastAPI.

Responsibilities:
- Handle frontend requests
- Manage application logic
- Process uploaded documents
- Coordinate AI operations
- Manage academic information
- Generate exam-ready answers

### 4.3 Database Layer

Built using PostgreSQL with pgvector.

Responsibilities:
- Store user information
- Store academic structures
- Store subject information
- Store document metadata
- Store extracted document sections and embeddings
- Store question banks and preparation records

### 4.4 Document Processing Layer

Initially uses PyMuPDF.

Responsibilities:
- Extract text from PDF files
- Preserve page references
- Split documents into smaller sections
- Prepare content for AI retrieval

### 4.5 AI and Retrieval Layer

Uses Retrieval-Augmented Generation (RAG).

Responsibilities:
- Retrieve relevant study material
- Generate embeddings for semantic search
- Find relevant document sections
- Generate answers using retrieved evidence
- Provide source references
- Clearly distinguish course material from external knowledge

## 5. Backend Module Structure

The backend will initially contain these modules:

| Module | Responsibility |
|---|---|
| Users | User accounts and authentication |
| Academics | University, regulation, branch, semester and subject information |
| Documents | Uploading and processing study materials |
| AI | Retrieval and answer generation |
| Exams | Question banks and marks-based answer generation |
| Analytics | Preparation progress and topic analysis |

## 6. Academic Data Structure

Academic information must be configurable rather than hardcoded.

Proposed hierarchy:

University → Regulation → Course → Branch → Semester → Subject

Each subject may contain:
- Official syllabus
- Study materials
- Previous question papers
- Question bank
- Exam pattern information

University-specific variations must be represented explicitly. The system must not assume that every JNTU institution follows identical academic documents.

## 7. Core Application Modules

### Ask the Knight
Question answering based on uploaded study material with page-level citations.

### The Scriptorium
Exam-ready answers for 2, 5, 10, 15 and custom marks.

### The Oracle
Historical question-paper analysis and transparent topic prioritization.

### Battle Intelligence
Syllabus coverage, preparation gaps and topic-level progress.

### The Final Night
Last-minute revision planning and active recall.

## 8. RAG Processing Workflow

1. Student uploads a PDF.
2. Backend receives the document.
3. PDF processing extracts text and page numbers.
4. Extracted text is divided into smaller sections.
5. Sections are converted into embeddings.
6. Embeddings and document metadata are stored.
7. Student asks a question.
8. Relevant sections are retrieved.
9. AI generates an answer using the retrieved evidence.
10. Answer and source references are returned to the student.

External knowledge must be clearly labelled and must never be presented as uploaded course material.

If adequate supporting evidence is unavailable, the system must communicate that limitation instead of inventing citations.

## 9. Security and Reliability

The application should eventually support:

- Secure user authentication
- User-specific document access
- File type and size validation
- Safe document processing
- API input validation
- Error handling
- Automated testing
- Protection of personal information

## 10. Development Strategy

Development will proceed incrementally.

**Phase 1 — Foundation**
- Repository structure
- Frontend setup
- Backend setup
- Database setup

**Phase 2 — Document Management**
- PDF upload
- PDF text extraction
- Document storage

**Phase 3 — Ask the Knight**
- Embeddings
- Vector search
- RAG implementation
- Page-level citations

**Phase 4 — The Scriptorium**
- Question bank management
- Marks-based answer generation

**Phase 5 — The Oracle**
- Historical paper analysis
- Topic prioritization

**Phase 6 — Preparation Intelligence**
- Syllabus coverage
- Weak-area analysis
- Revision planning

## 11. Future Expansion

The architecture should allow:
- Additional engineering branches
- University-specific academic configurations
- Study group collaboration
- Personalized preparation
- Additional AI and machine learning capabilities

## 12. Architecture Principle

Build a reliable, modular foundation first.

Prioritize source accuracy, explainability, maintainability and academic relevance over unnecessary technical complexity.

**Product principle: Course material first. External knowledge second. Sources always visible.**
