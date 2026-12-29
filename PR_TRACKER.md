# HireFlow Pull Request Tracker

| PR # | Branch | Title | Commit SHA | CI status | Merge status |
|---|---|---|---|---|---|
| #1 | `chore/project-scaffold` | chore: scaffold project structure and root configuration | `63c447a` | n/a (pre-CI) | MERGED |
| #2 | `chore/backend-foundation` | chore(backend): initialize FastAPI application foundation | `b699f07` | n/a (pre-CI) | MERGED |
| #3 | `chore/frontend-foundation` | chore(frontend): initialize React, TypeScript, Vite, and Tailwind setup | `29438b6` | n/a (pre-CI) | MERGED |
| #4 | `feat/database-foundation` | feat(db): add SQLAlchemy 2.0 integration and normalized ORM models | `3140ac0` | n/a (pre-CI) | MERGED |
| #5 | `feat/database-migrations` | feat(db): configure Alembic and initial schema migration | `dbd25d2` | n/a (pre-CI) | MERGED |
| #6 | `feat/config-management` | feat(config): add typed environment configuration and validation | `a2a195d` | n/a (pre-CI) | MERGED |
| #7 | `feat/structured-logging` | feat(observability): add structured JSON logging and request ID middleware | `53b4fc5` | n/a (pre-CI) | MERGED |
| #8 | `feat/api-error-handling` | feat(api): add consistent error handling and wire core middleware | `cf67ebe` | n/a (pre-CI) | MERGED |
| #9 | `test/initial-test-infrastructure` | test: set up backend pytest and frontend Vitest infrastructure | `041f037` | n/a (pre-CI) | MERGED |
| #10 | `docs/architecture-and-roadmap` | docs: add architecture documentation, README overview, and PR tracker | `bdbf40e` | n/a (pre-CI) | MERGED |
| #11 | `feat/user-registration` | feat(auth): add secure user registration with Argon2 hashing | `d6fc248` | n/a (pre-CI) | MERGED |
| #12 | `feat/user-login` | feat(auth): add JWT token helper for secure authentication | `a92d38d` | n/a (pre-CI) | MERGED |
| #13 | `feat/jwt-authentication` | feat(auth): add bearer JWT authentication and org membership dependencies | `342f8f1` | n/a (pre-CI) | MERGED |
| #14 | `feat/refresh-token-rotation` | feat(auth): implement login, logout, and refresh-token rotation with reuse detection | `ed9fb91` | n/a (pre-CI) | MERGED |
| #15 | `feat/password-reset` | feat(auth): add secure password reset workflow | `9b6d13f` | n/a (pre-CI) | MERGED |
| #16 | `feat/user-profile` | feat(users): add authenticated user profile endpoints | `c6a493d` | n/a (pre-CI) | MERGED |
| #17 | `feat/organization-management` | feat(orgs): add multi-tenant organization CRUD endpoints | `524b9ad` | n/a (pre-CI) | MERGED |
| #18 | `feat/organization-membership` | feat(orgs): add member listing, invitations, and role updates | `dd75258` | n/a (pre-CI) | MERGED |
| #19 | `feat/rbac-permissions` | feat(rbac): add centralized role-permission matrix | `183983d` | n/a (pre-CI) | MERGED |
| #20 | `test/authentication-security-suite` | test(auth): add authentication, token rotation, RBAC, and tenant isolation tests | `7f410fd` | n/a (pre-CI) | MERGED |
| #21 | `feat/job-creation` | feat(jobs): add job creation endpoint and schemas | `9bf2e82` | n/a (pre-CI) | MERGED |
| #22 | `feat/job-editing` | feat(jobs): add job retrieval, editing, and archiving endpoints | `76c8435` | n/a (pre-CI) | MERGED |
| #23 | `feat/job-description-fields` | feat(jobs): define structured job description metadata and enums | `1a7552c` | n/a (pre-CI) | MERGED |
| #24 | `feat/job-categories` | feat(jobs): expose job categories and employment type options API | `589abfa` | n/a (pre-CI) | MERGED |
| #25 | `feat/job-publishing` | feat(jobs): add draft, publish, and unpublish workflows | `9c86c4f` | n/a (pre-CI) | MERGED |
| #26 | `feat/public-job-listings` | feat(jobs): add public job listings with search, filters, sorting, and pagination | `0605a79` | n/a (pre-CI) | MERGED |
| #27 | `feat/job-search` | feat(jobs): add tenant-scoped job search, filter, sort, and pagination | `10cd40f` | n/a (pre-CI) | MERGED |
| #28 | `feat/job-filtering` | feat(jobs): extract reusable job filtering service | `d5fe334` | n/a (pre-CI) | MERGED |
| #29 | `feat/job-pagination` | feat(api): add shared pagination metadata schema and helper | `f0f2634` | n/a (pre-CI) | MERGED |
| #30 | `test/job-management-suite` | test(jobs): add job lifecycle, search, visibility, and tenant isolation tests | `ff93566` | n/a (pre-CI) | MERGED |
| #31 | `feat/candidate-profile` | feat(candidates): add candidate profile schemas and self-service endpoints | `beadbc3` | n/a (pre-CI) | MERGED |
| #32 | `feat/resume-upload` | feat(resumes): add secure resume file validation with magic-byte checks | `9fd5dc2` | n/a (pre-CI) | MERGED |
| #33 | `feat/resume-file-validation` | feat(storage): add safe local storage abstraction for resumes | `a436a88` | n/a (pre-CI) | MERGED |
| #34 | `feat/resume-storage` | feat(resumes): add resume upload, listing, and deletion endpoints | `aba84f6` | n/a (pre-CI) | MERGED |
| #35 | `feat/job-application` | feat(applications): add job application submission and candidate listing | `bbd27e3` | n/a (pre-CI) | MERGED |
| #36 | `feat/application-status` | feat(applications): add recruiter application status transition endpoint | `84cabd4` | n/a (pre-CI) | MERGED |
| #37 | `feat/application-history` | feat(applications): add chronological application status history endpoint | `0bebd8b` | n/a (pre-CI) | MERGED |
| #38 | `feat/candidate-search` | feat(candidates): add tenant-scoped candidate search and skill filtering | `db50f58` | n/a (pre-CI) | MERGED |
| #39 | `feat/candidate-filtering` | feat(candidates): extract reusable multi-skill candidate filter service | `4ba8ce1` | n/a (pre-CI) | MERGED |
| #40 | `test/application-workflow-suite` | test(applications): add resume validation and application lifecycle tests | `244c18d` | n/a (pre-CI) | MERGED |
| #41 | `feat/pdf-text-extraction` | feat(parser): add PDF text extraction using PyMuPDF | `3822082` | n/a (pre-CI) | MERGED |
| #42 | `feat/docx-text-extraction` | feat(parser): add DOCX text extraction using python-docx | `6bed038` | n/a (pre-CI) | MERGED |
| #43 | `feat/resume-parsing-pipeline` | feat(parser): add unified resume parsing pipeline | `7fdae19` | n/a (pre-CI) | MERGED |
| #44 | `feat/candidate-name-extraction` | feat(parser): add candidate name extractor | `ff3e12e` | n/a (pre-CI) | MERGED |
| #45 | `feat/contact-information-extraction` | feat(parser): add contact information extractor | `c3e69a9` | n/a (pre-CI) | MERGED |
| #46 | `feat/skill-extraction` | feat(parser): add boundary-aware skill extraction | `c68e142` | n/a (pre-CI) | MERGED |
| #47 | `feat/education-extraction` | feat(parser): add education and degree extraction | `6ed26a2` | n/a (pre-CI) | MERGED |
| #48 | `feat/experience-extraction` | feat(parser): add employment history and years-of-experience extraction | `8264bb9` | n/a (pre-CI) | MERGED |
| #49 | `feat/parsed-resume-review` | feat(parser): add resume parse trigger and candidate correction endpoints | `5bffa8a` | n/a (pre-CI) | MERGED |
| #50 | `test/resume-parser-evaluation` | test(parser): add resume parser accuracy and boundary evaluation tests | `36b37ca` | n/a (pre-CI) | MERGED |
| #51 | `feat/skill-normalization` | feat(matching): add canonical skill normalization and alias resolution | `5810911` | n/a (pre-CI) | MERGED |
| #52 | `feat/job-requirement-extraction` | feat(matching): add structured job requirement extraction | `cfb3fec` | n/a (pre-CI) | MERGED |
| #53 | `feat/text-embedding-service` | feat(matching): add reproducible semantic embedding and similarity service | `febd077` | n/a (pre-CI) | MERGED |
| #54 | `feat/semantic-job-matching` | feat(matching): add semantic, skill-coverage, and experience scoring functions | `ddb55df` | n/a (pre-CI) | MERGED |
| #55 | `feat/skill-coverage-scoring` | feat(matching): add fairness guardrail stripping protected characteristics | `5eabd9b` | n/a (pre-CI) | MERGED |
| #56 | `feat/experience-relevance-scoring` | feat(matching): add explainable score narrative and limitation generator | `89751c6` | n/a (pre-CI) | MERGED |
| #57 | `feat/explainable-match-score` | feat(matching): combine weighted signals in explainable matching engine | `e93ecd6` | n/a (pre-CI) | MERGED |
| #58 | `feat/missing-skills-analysis` | feat(matching): add application match evaluation API with missing-skill analysis | `45cdf83` | n/a (pre-CI) | MERGED |
| #59 | `feat/candidate-ranking` | feat(matching): add ranked candidates endpoint per job | `6833cf9` | n/a (pre-CI) | MERGED |
| #60 | `test/matching-model-evaluation` | test(matching): add Precision@K evaluation suite and AI matching documentation | `36240ca` | n/a (pre-CI) | MERGED |
| #61 | `feat/pipeline-stage-management` | feat(pipeline): add pipeline stage, interview, and scorecard schemas | `fa1f693` | n/a (pre-CI) | MERGED |
| #62 | `feat/candidate-shortlisting` | feat(pipeline): add recruiter candidate shortlisting endpoint | `76ff8c3` | n/a (pre-CI) | MERGED |
| #63 | `feat/candidate-rejection` | feat(pipeline): add recruiter rejection workflow with required reason | `2f52871` | n/a (pre-CI) | MERGED |
| #64 | `feat/pipeline-board` | feat(pipeline): add Kanban pipeline board aggregation endpoint | `6768c1a` | n/a (pre-CI) | MERGED |
| #65 | `feat/interview-scheduling` | feat(interviews): add interview scheduling and personal schedule endpoints | `3ffc913` | n/a (pre-CI) | MERGED |
| #66 | `feat/interviewer-assignment` | feat(interviews): add interviewer assignment endpoint | `6ff0a06` | n/a (pre-CI) | MERGED |
| #67 | `feat/interview-feedback` | feat(interviews): add structured interview feedback submission | `4f62c56` | n/a (pre-CI) | MERGED |
| #68 | `feat/interview-scorecards` | feat(interviews): add aggregated interview scorecard endpoint | `d1bc346` | n/a (pre-CI) | MERGED |
| #69 | `feat/candidate-timeline` | feat(pipeline): add unified application timeline endpoint | `47284bd` | n/a (pre-CI) | MERGED |
| #70 | `test/recruitment-pipeline-suite` | test(pipeline): add shortlist, interview, scorecard, and board tests | `c6f7543` | n/a (pre-CI) | MERGED |
| #71 | `feat/email-notification-service` | feat(notifications): add pluggable console/SMTP email service | `25a0608` | n/a (pre-CI) | MERGED |
| #72 | `feat/application-notifications` | feat(notifications): add in-app notification endpoints | `56b55b0` | n/a (pre-CI) | MERGED |
| #73 | `feat/interview-reminders` | feat(reminders): add upcoming interview reminder dispatcher | `4bf8f87` | n/a (pre-CI) | MERGED |
| #74 | `feat/background-task-processing` | feat(tasks): configure Celery and Redis background task processing | `d188d3e` | n/a (pre-CI) | MERGED |
| #75 | `feat/recruitment-dashboard` | feat(analytics): add recruiter dashboard summary metrics endpoint | `c81e919` | n/a (pre-CI) | MERGED |
| #76 | `feat/hiring-analytics` | feat(analytics): add hiring funnel stage breakdown endpoint | `9051586` | n/a (pre-CI) | MERGED |
| #77 | `feat/time-to-hire-analytics` | feat(analytics): add time-to-hire metrics endpoint | `68b3295` | n/a (pre-CI) | MERGED |
| #78 | `feat/recruiter-collaboration` | feat(collaboration): add internal application notes endpoints | `9b4d47b` | n/a (pre-CI) | MERGED |
| #79 | `feat/csv-report-export` | feat(exports): add formula-safe CSV application report export | `6357d14` | n/a (pre-CI) | MERGED |
| #80 | `test/analytics-and-notifications` | test(analytics): add analytics, CSV safety, and notification tests | `8853645` | n/a (pre-CI) | MERGED |
| #81 | `feat/immutable-audit-logs` | feat(audit): add append-only audit log service and admin read endpoint | `b3cf99d` | n/a (pre-CI) | MERGED |
| #82 | `fix/file-upload-security` | fix(security): add upload hardening against null bytes and macro payloads | `a02519c` | n/a (pre-CI) | MERGED |
| #83 | `feat/rate-limiting` | feat(security): add sliding-window rate limiting middleware | `c3fa895` | n/a (pre-CI) | MERGED |
| #84 | `fix/tenant-isolation-hardening` | fix(security): add OWASP security headers and wire rate limiter | `e83ff4e` | n/a (pre-CI) | MERGED |
| #85 | `feat/candidate-data-privacy` | feat(privacy): add candidate personal-data export endpoint | `bf588ec` | n/a (pre-CI) | MERGED |
| #86 | `feat/data-deletion-workflow` | feat(privacy): add account anonymization and resume purge workflow | `ba1afde` | n/a (pre-CI) | MERGED |
| #87 | `perf/database-query-optimization` | perf(db): add idempotent synthetic seed data script | `311d75b` | n/a (pre-CI) | MERGED |
| #88 | `perf/background-processing-optimization` | perf(api): add bounded pagination limit helpers | `4fb4462` | n/a (pre-CI) | MERGED |
| #89 | `test/security-and-load-suite` | test(security): add headers, upload hardening, and GDPR deletion tests | `ff955f1` | n/a (pre-CI) | MERGED |
| #90 | `docs/security-review` | docs(security): add threat model and security review report | `f29438d` | n/a (pre-CI) | MERGED |
| #91 | `feat/frontend-responsive-design` | feat(frontend): add responsive layout shell and typed API client | `9c6d710` | n/a (pre-CI) | MERGED |
| #92 | `feat/frontend-accessibility` | feat(frontend): add accessible Jobs, Login, Register, and Dashboard pages | `9650e89` | n/a (pre-CI) | MERGED |
| #93 | `test/frontend-component-suite` | test(frontend): expand component tests for landing, login, and register routes | `cc2948d` | n/a (pre-CI) | MERGED |
| #94 | `test/playwright-e2e-suite` | test(e2e): add Playwright configuration and core user-journey specs | `46ddf4d` | n/a (pre-CI) | MERGED |
| #95 | `ci/backend-pipeline` | ci(backend): add GitHub Actions pytest pipeline | `6a3733e` | pending | MERGED |
| #96 | `ci/frontend-pipeline` | ci(frontend): add GitHub Actions typecheck, test, and build pipeline | `5601541` | pending | MERGED |
| #97 | `ci/postgres-integration-pipeline` | ci(db): add PostgreSQL 16 migration integration pipeline | `fe16416` | pending | MERGED |
| #98 | `chore/docker-production-setup` | chore(docker): add production Dockerfiles, Nginx config, and Compose stack | `11da202` | pending | MERGED |
| #99 | `docs/production-deployment-guide` | docs(deploy): add production deployment guide and demo credentials | `0bc4433` | pending | MERGED |
| #100 | `release/hireflow-v1` | release: HireFlow v1.0.0 final documentation and PR ledger | pending | pending | open |
