# HireFlow AI Matching Methodology

HireFlow implements a deterministic, explainable, human-in-the-loop candidate-job matching pipeline with zero paid API requirements.

## Processing Pipeline
1. Validate PDF/DOCX upload and magic bytes.
2. Extract raw text (PyMuPDF / `python-docx`).
3. Parse structured fields (name, contact, skills, education, experience, years).
4. Normalize skill aliases (`postgres` → `postgresql`, `k8s` → `kubernetes`, etc.).
5. Extract structured job requirements from explicit `JobSkill` records and job description text.
6. Compute semantic similarity using TF-IDF + cosine similarity (scikit-learn), with optional Sentence Transformers (`EMBEDDING_BACKEND=sentence_transformers`).
7. Compute required-skill coverage, preferred-skill coverage, and experience relevance.
8. Combine weighted signals using normalized weights:
   - Semantic similarity: `0.40`
   - Required skill coverage: `0.35`
   - Preferred skill coverage: `0.10`
   - Experience relevance: `0.15`
9. Generate human-readable explanation, matched/missing skills, and explicit limitation notices.

## Fairness & Governance
- Protected attributes (gender, religion, caste, ethnicity, disability, age, photographs) are excluded via `bias_guard.py`.
- The engine **never automatically rejects candidates**; recruiters retain final decision authority.

## Evaluation
`backend/tests/test_matching_evaluation.py` runs a synthetic cohort evaluation verifying `Precision@2 = 1.0` and score separation.
