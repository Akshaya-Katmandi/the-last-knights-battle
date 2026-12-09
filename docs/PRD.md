# The Last Knight's Battle

## Product Requirements Document (PRD)

**Version:** 0.2  
**Status:** Initial Draft  
**Project Type:** AI-powered University Examination Preparation Platform

## 1. Product Overview

The Last Knight's Battle is an AI-powered university exam preparation platform that helps students organise study materials, understand difficult topics, prepare exam-ready answers, and plan their revision.

Students can upload syllabi, lecture notes, textbooks, previous examination papers, and question banks.

The platform uses AI to retrieve information from uploaded materials and can supplement it with external knowledge when appropriate. It must clearly distinguish between information grounded in the student's course material and additional external explanations.

## 2. Problem Statement

University students often prepare for examinations using information scattered across PDFs, textbooks, lecture notes, and previous examination papers.

This creates several problems:

- Finding relevant information takes time.
- Students struggle to prepare answers appropriate to different mark allocations.
- General-purpose AI tools may provide information that does not match the student's syllabus.
- Students cannot always distinguish official course content from additional explanations.
- Identifying important topics and planning revision can be difficult.

The product aims to make study material searchable, explainable, and useful for examination preparation.

## 3. Target Users

### Primary Users: Individual University Students

Students who want to upload course materials, ask questions, generate exam-style answers, practise previous questions, and organise revision.

### Secondary Users: Study Groups

Groups of students who may eventually want shared documents, common question banks, collaborative revision, and shared answer preparation.

**Initial priority:** Build and validate the individual student workflow first. Add group collaboration after the core product works reliably.

## 4. Product Goals

1. Allow students to upload and organise study documents.
2. Answer questions using uploaded material.
3. Supplement answers with external knowledge when appropriate.
4. Clearly label the source of every important piece of information.
5. Generate answers for standard and custom mark allocations.
6. Support question banks and previous examination papers.
7. Establish a foundation for topic analysis and personalised revision.

## 5. Core Features

### 5.1 The Scriptorium — Document Library

Students can upload supported study documents, initially PDF files.

The system should extract readable text, store document metadata, track processing status, and make processed content available for search.

### 5.2 Ask the Knight — Question Answering

Students can ask questions about their subjects.

The system should:

- Search uploaded study materials.
- Generate answers grounded in retrieved course content.
- Cite source documents and pages where possible.
- Supplement with external knowledge when useful.
- Clearly separate course-grounded information from external explanations.
- State when sufficient information is unavailable.
- Avoid fabricated citations or unsupported claims.

### 5.3 Exam-Ready Answer Generation

Students can request answers using:

- Standard formats: 2, 5, 10, and 15 marks.
- Custom mark allocations.

Answers should:

- Match the requested depth and structure.
- Prioritise course-grounded information.
- Clearly label external additions.
- Include citations for supporting material.
- Avoid padding with irrelevant information.

Mark allocation is a guide to answer depth, not a guarantee of examination marks.

### 5.4 Question Bank

Students can store questions from previous papers and question banks, associate them with subjects, and use them to generate exam-ready answers.

### 5.5 The Oracle — Examination Intelligence

A later release may analyse historical examination papers to identify recurring questions, frequently examined topics, and trends.

Predictions must be presented as estimates, not guarantees.

### 5.6 Battle Intelligence — Preparation Tracking

A later release may track syllabus coverage, reviewed topics, and areas requiring further attention.

The system must not confuse having uploaded study material with having mastered it.

### 5.7 The Final Night — Revision Planning

A later release may generate adjustable revision plans based on available study time, remaining topics, and student priorities.

## 6. Release Plan

### MVP

- PDF upload and processing.
- Search across uploaded documents.
- Question answering with course-material citations.
- Optional external explanations, clearly labelled.
- Standard and custom mark-based answer generation.
- Basic question bank.

### Version 2 — Examination Intelligence

- Historical paper analysis.
- Repeated-topic detection.
- Topic frequency reports.
- Transparent question-priority estimates.

### Version 3 — Personalised Preparation

- Personalised preparation tracking.
- Weak-area analysis.
- Revision planning.
- Study-group collaboration.

## 7. Source Accuracy and Trust Requirements

- Course-material answers must be grounded in retrieved uploaded content.
- External information must be visibly labelled as external.
- The platform must not present external information as if it came from a university document.
- Source references must point to the material actually used.
- Page references should be included when reliable.
- Conflicting sources must be disclosed.
- Missing evidence must be communicated clearly.
- Citations, quotations, and page numbers must never be fabricated.

## 8. Non-Functional Requirements

The system should be:

- Reliable.
- Secure.
- Maintainable.
- Responsive.
- Traceable.
- Extensible.

Student documents must not be accessible to unauthorised users. Generated answers should retain enough source information to allow users to verify important claims.

## 9. MVP Success Criteria

A test user should be able to:

1. Upload a supported PDF.
2. See its processing status.
3. Ask a question answered by uploaded material.
4. Receive a response with accurate source references.
5. Receive a clearly labelled external explanation when requested or useful.
6. Distinguish course-grounded content from external content.
7. Receive an honest insufficient-evidence response when neither source provides adequate support.
8. Generate answers using standard and custom mark allocations.
9. Use stored questions as inputs for answer generation.

## 10. Assumptions and Open Decisions

Initial assumptions:

- PDF is the first supported document format.
- Individual student workflows are the first implementation priority.
- Uploaded course material is the primary source for exam preparation.
- External knowledge is supplementary and must be labelled.
- Standard mark formats are 2, 5, 10, and 15, with custom marks supported.

Open decisions:

- Which university and examination format should be our first test case?
- Which external knowledge sources should be trusted?
- Should students be able to disable external knowledge entirely?
- What document size and upload limits should apply?
- Which languages should the first release support?
- When should study-group collaboration be introduced?

## 11. Out of Scope for the MVP

- Guaranteed examination predictions.
- Automated grading that claims to reproduce examiner marks.
- Full learning-management-system functionality.
- Real-time group collaboration.
- A dedicated mobile application.
- Support for every university's examination format.

## 12. Product Principle

**Course material first. External knowledge second. Sources always visible.**

The platform should help students learn more without confusing supplementary explanations with their official course content.