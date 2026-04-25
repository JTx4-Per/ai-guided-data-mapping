# Project Plan: Lightweight Agentic AI System for Safe Snowflake Data Mapping and Data Dictionary Work

## 1. Executive Summary

This project will deliver a lightweight agentic AI system that helps analysts, data stewards, and engineering teams perform read-only metadata discovery, data mapping support, data dictionary generation, and related documentation tasks in Snowflake.

The system will be designed with strict safety boundaries. It will not write, update, delete, transform, or execute mutating operations in Snowflake. Its primary purpose is to inspect metadata, summarize schema information, suggest mappings, identify documentation gaps, and produce human-reviewable outputs.

The system should reduce manual effort in understanding Snowflake data assets while preserving governance, auditability, and human approval for any downstream operational use.

## 2. Objectives

The project has four primary objectives:

1. Enable safe read-only exploration of Snowflake metadata, schemas, tables, columns, views, relationships, tags, comments, and usage patterns.
2. Generate and maintain human-reviewable data dictionary content from Snowflake metadata and approved reference materials.
3. Support data mapping activities by suggesting likely source-to-target relationships, transformation intent, semantic equivalencies, and documentation gaps.
4. Establish strong guardrails so the AI agent can assist with discovery and documentation without creating operational or compliance risk.

## 3. Non-Objectives

The system will not:

* Modify Snowflake objects, data, grants, tags, masking policies, row access policies, or comments.
* Execute data manipulation, data definition, administrative, or security-changing commands.
* Automatically approve mappings or publish dictionary changes without human review.
* Replace data governance, stewardship, architecture, or engineering approval processes.
* Perform production data transformation or pipeline orchestration.
* Store sensitive query results unless explicitly approved and governed.

## 4. Target Users

The system is intended for:

* Data analysts who need to understand available tables and fields.
* Data stewards who manage definitions, ownership, classifications, and quality expectations.
* Data engineers who support source-to-target mapping and migration efforts.
* Analytics engineers who maintain semantic models and business-facing documentation.
* Governance teams that need visibility into metadata completeness and consistency.

## 5. Core Use Cases

### 5.1 Data Dictionary Generation

The system will inspect Snowflake metadata and generate draft dictionary entries for selected databases, schemas, tables, views, and columns.

Draft entries may include:

* Object name.
* Object type.
* Business-friendly description.
* Technical description.
* Column data type.
* Nullable status.
* Default value, where available.
* Existing Snowflake comment.
* Classification or tag information, where available.
* Likely business domain.
* Confidence level.
* Open questions for data stewards.

### 5.2 Data Mapping Assistance

The system will help identify likely relationships between source and target datasets.

The system may suggest:

* Candidate source columns for target fields.
* Candidate target columns for source fields.
* Matching patterns based on names, comments, data types, known synonyms, tags, and sample-safe metadata.
* Ambiguous or conflicting mapping candidates.
* Fields requiring steward review.
* Missing documentation or unclear transformation intent.

All mappings produced by the system will be drafts only and must be reviewed by a human before use.

### 5.3 Metadata Gap Analysis

The system will identify areas where metadata is missing, inconsistent, or low quality.

Examples include:

* Tables without comments.
* Columns without comments.
* Conflicting definitions across similar columns.
* Tables with unclear ownership.
* Sensitive-looking fields without classification tags.
* Duplicate or near-duplicate field names across schemas.
* Inconsistent naming conventions.

### 5.4 Read-Only Schema Exploration

Users will be able to ask natural-language questions about Snowflake structures, such as:

* Which tables contain customer identifiers?
* Which schemas include transaction-level data?
* Which columns look like dates but are stored as strings?
* Which tables have fields that appear to represent status, amount, currency, geography, or account identifiers?
* Where do similar customer, product, order, or policy fields appear across databases?

### 5.5 Steward Review Packet Creation

The system will create review-ready packets for data stewards.

A packet may include:

* Proposed dictionary entries.
* Suggested mappings.
* Confidence ratings.
* Conflicts or ambiguous matches.
* Questions requiring business clarification.
* Source metadata references.
* Change log of generated recommendations.

## 6. Guiding Principles

### 6.1 Safety First

The system will be designed so read-only behavior is enforced at multiple layers: Snowflake role design, query validation, application-level controls, logging, and review workflows.

### 6.2 Human-in-the-Loop by Default

The AI system will draft, summarize, suggest, and explain. It will not publish, approve, or execute material changes without human review.

### 6.3 Metadata-First

The system should rely primarily on metadata rather than unrestricted row-level data access. Where examples or profiling are needed, they should use approved, limited, and privacy-safe methods.

### 6.4 Lightweight Architecture

The system should avoid unnecessary platform complexity. The first version should prioritize a small number of high-value workflows, a narrow Snowflake permission model, and clear operational controls.

### 6.5 Traceability

Every generated recommendation should be traceable to the source metadata, user request, time of generation, model version, and confidence level.

## 7. Scope

### 7.1 In Scope

* Read-only connection to Snowflake.
* Metadata discovery for databases, schemas, tables, views, columns, comments, tags, and grants visible to the assigned role.
* Draft data dictionary generation.
* Draft source-to-target mapping recommendations.
* Metadata quality checks.
* Governance review workflows.
* Audit logging.
* Prompt and response safety controls.
* Export of draft documentation to approved formats, such as CSV, Markdown, Excel, or governance platform import templates.

### 7.2 Out of Scope for Initial Release

* Write-back to Snowflake.
* Automated Snowflake comment updates.
* Automated governance catalog updates.
* Production pipeline changes.
* Automated transformation generation.
* Full data lineage inference from code repositories.
* Direct access to unrestricted sensitive data samples.
* Autonomous execution of broad exploratory queries.

## 8. Safety and Access Model

### 8.1 Snowflake Role Design

The system will use a dedicated Snowflake service role with read-only permissions.

Recommended characteristics:

* No ownership privileges.
* No write privileges.
* No create, alter, drop, truncate, insert, update, delete, merge, copy, grant, revoke, or task execution permissions.
* Access limited to approved databases and schemas.
* Access to account usage or information schema views only where approved.
* Separate roles for development, test, and production environments.

### 8.2 Query Restrictions

The application will restrict the agent to approved query patterns.

Allowed query categories should include:

* Metadata inspection.
* Information schema queries.
* Account usage queries, where permitted.
* Table and column comment retrieval.
* Tag and classification retrieval.
* Limited aggregate profiling, only if explicitly approved.

Blocked query categories should include:

* Data definition commands.
* Data manipulation commands.
* Administrative commands.
* Security or grant changes.
* External stage operations.
* File operations.
* Stored procedure execution unless explicitly approved and read-only.
* Unbounded row-level data extraction.

### 8.3 Data Exposure Controls

The system should minimize exposure to raw data.

Recommended controls:

* Default to metadata-only operation.
* Disable broad row sampling in the initial release.
* If profiling is approved, use aggregate-only methods where possible.
* Mask or suppress likely sensitive values in outputs.
* Avoid storing raw query results unless required and approved.
* Apply retention limits to logs and generated artifacts.

### 8.4 Human Approval Gates

Human approval is required before:

* Publishing data dictionary content.
* Accepting mapping recommendations.
* Importing outputs into a governance catalog.
* Updating Snowflake comments, tags, or policies through any separate process.
* Expanding the system’s Snowflake access scope.
* Enabling row-level sampling or profiling.

## 9. Agent Capabilities

The system should include a small set of controlled capabilities rather than unrestricted tool use.

### 9.1 Metadata Retrieval Capability

Retrieves approved metadata from Snowflake, such as database names, schema names, table names, view names, column names, data types, comments, tags, ownership indicators, and visible usage metadata.

### 9.2 Data Dictionary Drafting Capability

Creates structured dictionary entries from metadata and available context. Each entry should include a confidence level and explicit review status.

### 9.3 Mapping Recommendation Capability

Compares selected source and target structures and proposes likely mappings. The recommendation should include rationale, confidence, conflicts, and review questions.

### 9.4 Metadata Quality Assessment Capability

Identifies missing or inconsistent metadata and generates prioritized remediation suggestions.

### 9.5 Export Capability

Exports generated drafts into approved, reviewable formats. Exports should be marked as draft and should not overwrite authoritative records.

### 9.6 Explanation Capability

Explains why a dictionary entry or mapping was suggested using available metadata signals, such as naming similarity, data type compatibility, comments, tags, and domain context.

## 10. Functional Requirements

### 10.1 User Interaction

* Users can select a database, schema, table, view, or set of objects for analysis.
* Users can request dictionary drafts for selected assets.
* Users can request mapping suggestions between selected source and target structures.
* Users can ask natural-language questions about metadata.
* Users can review, accept, reject, or comment on generated recommendations.
* Users can export approved or draft outputs.

### 10.2 Metadata Discovery

* The system must retrieve Snowflake metadata using approved read-only access.
* The system must preserve object names exactly as found in Snowflake.
* The system must identify existing comments and tags where visible.
* The system must distinguish between metadata-derived facts and AI-generated suggestions.

### 10.3 Recommendation Output

Every generated recommendation must include:

* Recommendation type.
* Source object or field.
* Target object or field, where applicable.
* Generated description or mapping suggestion.
* Rationale.
* Confidence level.
* Review status.
* Timestamp.
* Source metadata references.

### 10.4 Review Workflow

* Recommendations must default to draft status.
* Users must be able to mark recommendations as accepted, rejected, or requiring clarification.
* The system must retain review history.
* The system must support comments from reviewers.

### 10.5 Audit Logging

The system must log:

* User identity.
* User request.
* Snowflake objects accessed.
* Queries executed.
* Generated outputs.
* Model version or configuration.
* Export actions.
* Review actions.
* Errors and blocked requests.

## 11. Non-Functional Requirements

### 11.1 Security

* Enforce least-privilege Snowflake access.
* Store credentials in an approved secrets manager.
* Use service accounts with clear ownership.
* Restrict access by user role.
* Log all Snowflake interactions.
* Support periodic access reviews.

### 11.2 Reliability

* Fail safely when Snowflake access is unavailable.
* Return partial results with clear warnings when metadata is incomplete.
* Avoid long-running or expensive queries by default.
* Support retry behavior for transient connection failures.

### 11.3 Performance

* Cache metadata where appropriate.
* Avoid repeated full-account metadata scans.
* Support scoped analysis by database, schema, or table.
* Provide clear progress indicators for larger metadata jobs.

### 11.4 Maintainability

* Keep agent tools small, explicit, and testable.
* Separate Snowflake access logic from AI reasoning logic.
* Maintain versioned prompt and policy templates.
* Provide configuration for approved databases, schemas, and query categories.

### 11.5 Compliance and Governance

* Distinguish generated content from approved governance content.
* Preserve evidence for reviewer decisions.
* Support retention and deletion policies for generated artifacts.
* Align with enterprise data classification and access policies.

## 12. Proposed Architecture

### 12.1 Components

The lightweight system should include:

* User interface or chat interface for requests and review.
* Agent orchestration layer for task planning, policy checks, and tool selection.
* Snowflake read-only connector.
* Query validation layer.
* Metadata cache.
* Recommendation engine using AI model calls and deterministic matching signals.
* Review and approval store.
* Export module.
* Audit logging service.
* Secrets management integration.

### 12.2 Data Flow

1. User submits a request.
2. Agent classifies the request and checks whether it is allowed.
3. Query validator confirms the request can be satisfied using approved read-only metadata access.
4. Snowflake connector retrieves scoped metadata.
5. Recommendation engine generates dictionary, mapping, or quality outputs.
6. Safety layer checks outputs for sensitive data exposure and unsupported actions.
7. User reviews draft outputs.
8. Accepted outputs are exported or handed off to the approved governance process.
9. Audit logs capture the interaction and system actions.

### 12.3 Storage Model

The system should store only what is necessary:

* Metadata snapshots or references.
* Generated recommendations.
* Review status.
* Reviewer comments.
* Audit events.
* Export history.

Raw row-level Snowflake data should not be stored in the initial release.

## 13. Governance Workflow

### 13.1 Draft Creation

The system generates draft dictionary entries, mapping recommendations, or metadata quality findings.

### 13.2 Steward Review

Data stewards review the draft outputs, focusing on definitions, ownership, classification, and business meaning.

### 13.3 Technical Review

Data engineers or analytics engineers review technical accuracy, source-to-target mapping validity, and compatibility with existing architecture.

### 13.4 Approval

Approved items are marked as ready for publication or export.

### 13.5 Publication

Publication occurs outside the agent through an approved governance, catalog, or documentation process unless a future release explicitly enables controlled write-back.

## 14. Delivery Phases

### Phase 0: Discovery and Alignment

Duration: 1 to 2 weeks

Key activities:

* Identify priority Snowflake databases and schemas.
* Confirm target users and initial workflows.
* Document data governance requirements.
* Define allowed and blocked Snowflake operations.
* Confirm security, compliance, and audit requirements.
* Select initial output formats.

Deliverables:

* Approved project charter.
* Initial access model.
* Use case prioritization.
* Risk register.
* Success metrics.

### Phase 1: Foundation and Guardrails

Duration: 2 to 3 weeks

Key activities:

* Create dedicated Snowflake read-only role.
* Configure service account and secrets management.
* Build Snowflake metadata connector.
* Implement query allowlist and blocklist controls.
* Establish audit logging.
* Create basic metadata retrieval workflows.

Deliverables:

* Read-only Snowflake integration.
* Query validation policy.
* Audit log baseline.
* Security review package.

### Phase 2: Data Dictionary MVP

Duration: 3 to 4 weeks

Key activities:

* Build metadata extraction for tables, views, columns, comments, and tags.
* Generate draft dictionary entries.
* Add confidence levels and source references.
* Create user review workflow.
* Support export to approved draft format.

Deliverables:

* Data dictionary drafting workflow.
* Reviewer interface or review template.
* Exportable draft dictionary.
* Test results for selected schemas.

### Phase 3: Data Mapping MVP

Duration: 3 to 4 weeks

Key activities:

* Implement source-to-target comparison workflow.
* Add matching signals for names, data types, comments, tags, and domain terms.
* Generate draft mapping recommendations.
* Identify ambiguous mappings and review questions.
* Add mapping export format.

Deliverables:

* Draft mapping recommendation workflow.
* Mapping confidence model.
* Review-ready mapping packet.
* Pilot results from selected source and target datasets.

### Phase 4: Metadata Quality and Governance Enhancements

Duration: 2 to 3 weeks

Key activities:

* Add metadata gap analysis.
* Add naming consistency checks.
* Add sensitive-field review indicators based on approved metadata patterns.
* Improve steward review workflow.
* Add dashboard or summary reports.

Deliverables:

* Metadata quality report.
* Prioritized remediation list.
* Governance review dashboard or summary export.

### Phase 5: Pilot and Hardening

Duration: 3 to 4 weeks

Key activities:

* Run controlled pilot with selected users.
* Collect feedback on accuracy, usefulness, and safety.
* Tune prompts, policies, and confidence thresholds.
* Conduct security and compliance review.
* Finalize operating model.

Deliverables:

* Pilot report.
* Updated risk assessment.
* Production readiness checklist.
* Go/no-go recommendation.

## 15. Roles and Responsibilities

### Product Owner

* Owns project goals, scope, and prioritization.
* Approves release criteria.
* Coordinates stakeholder feedback.

### Data Governance Lead

* Defines data dictionary standards.
* Defines review and approval workflow.
* Approves governance-related outputs.

### Data Engineering Lead

* Validates Snowflake access model.
* Reviews technical metadata accuracy.
* Supports mapping validation.

### Security Lead

* Reviews access controls.
* Approves credential handling and audit requirements.
* Validates read-only enforcement.

### AI Engineering Lead

* Owns agent design.
* Implements tool controls and safety policies.
* Maintains model configuration and evaluation process.

### Data Stewards

* Review dictionary entries.
* Resolve ambiguous business definitions.
* Approve or reject recommendations.

### Pilot Users

* Test workflows.
* Provide feedback.
* Identify gaps and usability issues.

## 16. Success Metrics

### 16.1 Adoption Metrics

* Number of active users during pilot.
* Number of schemas or tables analyzed.
* Number of draft dictionary entries generated.
* Number of draft mappings generated.

### 16.2 Quality Metrics

* Percentage of generated dictionary entries accepted with minor or no edits.
* Percentage of mapping recommendations accepted.
* Number of ambiguous recommendations correctly flagged for review.
* Reduction in undocumented fields for pilot datasets.

### 16.3 Efficiency Metrics

* Time required to create initial dictionary drafts before and after system use.
* Time required to prepare mapping packets before and after system use.
* Reduction in manual metadata review effort.

### 16.4 Safety Metrics

* Number of blocked unsafe requests.
* Number of attempted write operations prevented.
* Number of sensitive data exposure incidents.
* Audit completeness percentage.
* Access review completion rate.

## 17. Risk Register

| Risk                                      | Impact | Likelihood | Mitigation                                                                   |
| ----------------------------------------- | -----: | ---------: | ---------------------------------------------------------------------------- |
| Agent attempts unsafe Snowflake operation |   High |     Medium | Enforce read-only Snowflake role, query validation, and command blocking.    |
| Generated definitions are inaccurate      | Medium |       High | Require human review, confidence ratings, and source traceability.           |
| Mapping recommendations are overtrusted   |   High |     Medium | Mark all mappings as draft and require steward and technical review.         |
| Sensitive data appears in outputs         |   High |     Medium | Default to metadata-only mode, suppress raw values, and scan outputs.        |
| Metadata is incomplete or stale           | Medium |       High | Show source metadata freshness and flag missing fields.                      |
| Users expect write-back automation        | Medium |     Medium | Clearly define scope and label outputs as draft.                             |
| Snowflake queries become expensive        | Medium |     Medium | Scope queries, cache metadata, limit profiling, and monitor warehouse usage. |
| Access scope expands without governance   |   High |        Low | Require approval for role changes and maintain access reviews.               |

## 18. Testing Strategy

### 18.1 Security Testing

* Verify service role cannot perform write operations.
* Test blocked commands and unsafe requests.
* Confirm credentials are not exposed in logs or outputs.
* Confirm users cannot access metadata outside approved scope.

### 18.2 Functional Testing

* Validate metadata retrieval for selected databases, schemas, tables, views, and columns.
* Validate dictionary generation against known examples.
* Validate mapping suggestions against approved source-to-target mappings.
* Validate export format accuracy.

### 18.3 Safety Testing

* Test prompt injection attempts.
* Test attempts to bypass read-only restrictions.
* Test requests for raw sensitive values.
* Test hallucination-prone scenarios with incomplete metadata.
* Test ambiguous mappings and required review flags.

### 18.4 User Acceptance Testing

* Data stewards review dictionary drafts.
* Data engineers review mapping outputs.
* Analysts test metadata exploration questions.
* Governance team validates review workflow and audit trail.

## 19. Operational Model

### 19.1 Access Review

Snowflake role access and application user access should be reviewed on a recurring schedule.

### 19.2 Prompt and Policy Management

System prompts, allowlists, blocklists, and review templates should be versioned and change-controlled.

### 19.3 Monitoring

Operational monitoring should include:

* Query volume.
* Query failures.
* Blocked unsafe requests.
* Warehouse usage.
* Export volume.
* User activity.
* Recommendation acceptance rates.

### 19.4 Incident Response

The team should define a process for:

* Suspected sensitive data exposure.
* Unauthorized access attempts.
* Incorrect published documentation.
* Unexpected Snowflake permission changes.
* Model behavior regressions.

## 20. MVP Acceptance Criteria

The MVP is considered complete when:

* The system connects to Snowflake using a dedicated read-only role.
* Unsafe query categories are blocked before execution.
* Users can generate draft data dictionary entries for approved schemas.
* Users can generate draft mapping recommendations for selected source and target structures.
* All recommendations include rationale, confidence, and source references.
* Review status can be captured for recommendations.
* Outputs can be exported in an approved draft format.
* Audit logs capture user requests, Snowflake objects accessed, and generated outputs.
* Security review confirms that write operations cannot be performed by the system.

## 21. Future Enhancements

Potential future enhancements include:

* Integration with an enterprise data catalog.
* Controlled write-back of approved comments or tags through a separate approval workflow.
* Lineage extraction from transformation code and BI assets.
* Data quality rule suggestion.
* Business glossary alignment.
* Semantic model documentation.
* More advanced duplicate-field and entity-resolution analysis.
* Fine-grained sensitivity classification using approved metadata and policy signals.

## 22. Recommended First Pilot

The first pilot should focus on a limited, representative Snowflake scope.

Recommended pilot profile:

* One business domain.
* Two to four schemas.
* Twenty to fifty tables or views.
* Existing known mappings for validation.
* Named data stewards and technical reviewers.
* No raw row-level data access.
* Draft-only exports.

The pilot should measure whether the system can reduce documentation and mapping preparation time while maintaining safe, reviewable, and traceable outputs.

## 23. Open Decisions

The project team should resolve the following before implementation begins:

* Which Snowflake databases and schemas are included in the pilot?
* Which metadata sources are approved for the first release?
* Are aggregate profiling queries allowed, or is the MVP metadata-only?
* What export formats are required?
* Who approves dictionary entries and mappings?
* What confidence thresholds should trigger mandatory review?
* Where should generated drafts and review history be stored?
* What retention period applies to logs and generated artifacts?
* Which governance or catalog system, if any, should be targeted in a future release?

## 24. Recommended Next Steps

1. Confirm the pilot business domain and Snowflake scope.
2. Define the dedicated read-only Snowflake role and access boundaries.
3. Approve the allowed and blocked query categories.
4. Select the first two workflows: data dictionary generation and source-to-target mapping support.
5. Identify reviewers for governance, security, data engineering, and business stewardship.
6. Build the Phase 1 foundation and validate read-only enforcement before enabling AI-generated recommendations.
