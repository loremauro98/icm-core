---
name: skills-route
description: High-level intent router and subagent bundling authority. Classifies tasks into 8 functional categories (code creation/architecture, debugging, data filtering, population statistics, visualization, literature/databases, checkpoints/maintenance, and agent/skill verification) to determine the exact skill stack to activate.
---

# `skills-route` — Skill Taxonomy & High-Level Intent Router

> **Single Canonical Authority for Skill Selection & Subagent Bundling.**  
> Consulted by [`skills-orchestrator`](../skills-orchestrator/SKILL.md) at session start, mid-session phase transitions, and when dispatching subagents.

---

## 1. High-Level Intent Categories

When an agent receives a prompt, it matches the user's intent to one of the 8 categories below, determines the **Active Skill Stack**, and invokes the primary skill before touching files.

```mermaid
flowchart TD
    UserAsk["User Prompt / Session Start"] --> IntentRouter{"Identify High-Level Intent"}

    IntentRouter -->|"1. Build / Modify / Spec Code"| C1["superpowers default (brainstorming → writing-plans → TDD → verification)\nopt-in: fable-* / goal / strict-agent-pipeline"]
    IntentRouter -->|"2. Fix Bug / Issue"| C2["systematic-debugging"]
    IntentRouter -->|"3. Filter / Mask Data"| C3["transparent-data-masker"]
    IntentRouter -->|"4. Population / Neural Stats"| C4["statistical-batch-orchestrator\n± peri-event-tuning"]
    IntentRouter -->|"5. Plot / Present / Review"| C5["datavis / master-presenter\nscientific-pdf-dashboard / flavio"]
    IntentRouter -->|"6. Literature / Bio DBs"| C6["literature-search\n± Antigravity Bio Plugins"]
    IntentRouter -->|"7. Wrap Up / Save Milestone"| C7["verification-before-completion → project-checkpoint\n→ robustness-audit → icm-maintenance"]
    IntentRouter -->|"8. Agent / Skill Verification"| C8["fable-judge / diagnosing-superpowers"]
```

---

### Category 1: Feature Creation, Refactoring, Architecture & Code Modification
- **Trigger:** Adding new functionality, refactoring modules, migrating code into sub-projects, scaffolding ICM packages, modifying analytical logic, Fable-style structured verification (`fable-*`), autonomous overnight runs (`/goal`), or elevating task ambition (`/be-ambitious`).
- **Category 1 Precedence Rule:**
  1. **`superpowers` is the default engineering workflow:** [`brainstorming`](../brainstorming/SKILL.md) $\rightarrow$ [`writing-plans`](../writing-plans/SKILL.md) $\rightarrow$ [`test-driven-development`](../test-driven-development/SKILL.md) $\rightarrow$ [`verification-before-completion`](../verification-before-completion/SKILL.md).
  2. **`fable-*` is opt-in for standalone problem-solving or adversarial verification:** use [`fable-method`](../fable-method/SKILL.md) / [`fable-loop`](../fable-loop/SKILL.md) when requested or on multi-step tasks without a task-specific skill, [`fable-domain`](../fable-domain/SKILL.md) to author a domain skill bundle, and [`fable-judge`](../fable-judge/SKILL.md) for adversarial diff/verification audits.
  3. **`goal` is opt-in for unattended or overnight execution:** invoke [`goal`](../goal/SKILL.md) only when `/goal` or an unattended run is explicitly requested.
  4. **`strict-agent-pipeline` aligns with `CODE_PIPELINE.md` + `AGENTS.md`:** [`strict-agent-pipeline`](../strict-agent-pipeline/SKILL.md) enforces the 9-step repository modification workflow (read `AGENTS.md` + local `CONTEXT.md` $\rightarrow$ plan $\rightarrow$ edit $\rightarrow$ headless tests $\rightarrow$ downstream sync $\rightarrow$ cleanup $\rightarrow$ docs; `graphify update .` runs strictly at `/project-checkpoint` or new packages).
- **Skill Stack:**
  - **Ambition, multi-expert debate & external planning:** [`be-ambitious`](../be-ambitious/SKILL.md), [`experts_council`](../experts_council/SKILL.md), [`prompter`](../prompter/SKILL.md) (for `plan=delegate`)
  - **Default `superpowers` chain & execution helpers:** [`brainstorming`](../brainstorming/SKILL.md) $\rightarrow$ [`writing-plans`](../writing-plans/SKILL.md) $\rightarrow$ [`using-git-worktrees`](../using-git-worktrees/SKILL.md) $\rightarrow$ [`subagent-driven-development`](../subagent-driven-development/SKILL.md) / [`executing-plans`](../executing-plans/SKILL.md) / [`dispatching-parallel-agents`](../dispatching-parallel-agents/SKILL.md) $\rightarrow$ [`test-driven-development`](../test-driven-development/SKILL.md) $\rightarrow$ [`requesting-code-review`](../requesting-code-review/SKILL.md) / [`receiving-code-review`](../receiving-code-review/SKILL.md) $\rightarrow$ [`verification-before-completion`](../verification-before-completion/SKILL.md) $\rightarrow$ [`finishing-a-development-branch`](../finishing-a-development-branch/SKILL.md)
  - **Opt-in `fable-*` & autonomous orchestrators:** [`fable-method`](../fable-method/SKILL.md), [`fable-loop`](../fable-loop/SKILL.md), [`fable-judge`](../fable-judge/SKILL.md), [`fable-domain`](../fable-domain/SKILL.md), [`goal`](../goal/SKILL.md)
  - **Repository structure, pipeline & exploration:** [`strict-agent-pipeline`](../strict-agent-pipeline/SKILL.md), [`module-migrator`](../module-migrator/SKILL.md), [`icm-init`](../icm-init/SKILL.md), [`graphify`](../graphify/SKILL.md) (read/query graph before edits)
- **Hard Rule:** Red/green TDD is mandatory. Never write implementation code before a failing unit test exists and passes headless. For `/goal` runs, adhere to the 5 pillars of unattended execution and emit the completion token only upon full verified success.

### Category 2: Bug Investigation & Failure Diagnosis
- **Trigger:** Unexpected outputs, test failures, regressions, performance drops, or crashes.
- **Skill Stack:** [`systematic-debugging`](../systematic-debugging/SKILL.md).
- **Hard Rule:** 4-phase disciplined root cause tracing. Never apply speculative "fixes" without proving the root cause first.

### Category 3: Data Preprocessing, Filtering & Masking
- **Trigger:** Dropping rows/frames, applying immobility speed filters, masking zones or arena boundaries.
- **Skill Stack:** [`transparent-data-masker`](../transparent-data-masker/SKILL.md).
- **Hard Rule:** Scientific transparency mandate. Whenever frames or rows are excluded, the code MUST independently track, calculate, and log the exact drop counts for *each specific criterion* before applying the combined mask.

### Category 4: Neural & Population Statistics
- **Trigger:** Single-unit tuning, place fields, encoding/decoding models, population manifold analysis, peri-event response profiles.
- **Skill Stack:**
  - Cohort scaling & null distributions: [`statistical-batch-orchestrator`](../statistical-batch-orchestrator/SKILL.md)
  - Time-locked action/event baselines (`--profile science`): `peri-event-tuning` (`.agents/skills/peri-event-tuning/SKILL.md`)
  - Interactive notebook pickle fixes: [`jupyter-pickle-rescuer`](../jupyter-pickle-rescuer/SKILL.md)
  - Safe one-off parameter probes: [`run-experiment`](../run-experiment/SKILL.md)
- **Hard Rule:** Autocorrelation destroys naive Gaussian/permutation nulls. Evaluate exact circular-shift or block-permutation null distributions, and apply multiple comparisons correction (e.g. Benjamini-Hochberg FDR). Never hardcode analytical cutoffs.

### Category 5: Visualization, Presentation & Peer Review
- **Trigger:** Generating charts, paper figures, PDF walkthrough decks, or auditing analytical reports.
- **Skill Stack:**
  - Standalone figures & publication plots: [`datavis`](../datavis/SKILL.md)
  - Multi-page narrative walkthrough decks: [`master-presenter`](../master-presenter/SKILL.md)
  - Metrics-driven technical dashboards: [`scientific-pdf-dashboard`](../scientific-pdf-dashboard/SKILL.md)
  - Hyper-critical naive peer review: [`flavio`](../flavio/SKILL.md)
- **Hard Rule:** Plot percentages, not raw counts. For presentations, enforce the hard 260-word limit per page and explicit "where to look" annotations.

### Category 6: Scientific Literature & External Biological Databases
- **Trigger:** Reviewing published methods, querying gene/protein data, looking up chemical ligands, or fetching structures.
- **Skill Stack:**
  - Multidisciplinary expert debate: [`experts_council`](../experts_council/SKILL.md)
  - Comprehensive literature review (`--profile science`): `literature-search` (`.agents/skills/literature-search/SKILL.md`)
  - Validating statistical claims against papers (`--profile science`): `scientific-bullshit-detector` (`.agents/skills/scientific-bullshit-detector/SKILL.md`)
  - Literature-to-algorithm translation (`--profile science`): `literature-to-algorithm` (`.agents/skills/literature-to-algorithm/SKILL.md`)
  - **Dynamic Catalog Match (Antigravity Science Plugins):** Match prompt intent against available database skills:
    - Papers / Abstracts: `pubmed-database`, `literature-search-openalex`, `literature-search-biorxiv`, `literature-search-arxiv`, `literature-search-europepmc`
    - Proteins / Sequences: `uniprot-database`, `ncbi-sequence-fetch`, `protein-sequence-msa`, `protein-sequence-similarity-search`, `interpro-database`
    - 3D Structures / Visualization: `pdb-database`, `pymol`, `alphafold-database-fetch-and-analyze`, `foldseek-structural-search`, `biomolecular-structure-viewer`
    - Chemicals / Targets: `chembl-database`, `pubchem-database`, `opentargets-database`
    - Genetics / Genomics: `gtex-database`, `dbsnp-database`, `clinvar-database`, `jaspar-database`, `ensembl-database`, `gnomad-database`

### Category 7: Session Wrap-Up, Maintenance, Skill Authoring & Checkpoint
- **Trigger:** Wrapping up a phase of work, formatting code, auditing checkpoints, archiving task logs, milestone knowledge graph updates, distilling workflows into skills, or committing/pushing.
- **Skill Stack:**
  - Verification & branch completion: [`verification-before-completion`](../verification-before-completion/SKILL.md) $\rightarrow$ [`finishing-a-development-branch`](../finishing-a-development-branch/SKILL.md)
  - Checkpoint, parameter/test audit & maintenance: [`project-checkpoint`](../project-checkpoint/SKILL.md) $\rightarrow$ [`robustness-audit`](../robustness-audit/SKILL.md) $\rightarrow$ [`icm-maintenance`](../icm-maintenance/SKILL.md)
  - Knowledge graph sync & scaffolding (milestone-only): [`graphify`](../graphify/SKILL.md), [`graphify-agentic-extraction`](../graphify-agentic-extraction/SKILL.md), [`icm-init`](../icm-init/SKILL.md)
  - Skill distillation, authoring & governance: [`lookback`](../lookback/SKILL.md), [`writing-skills`](../writing-skills/SKILL.md), [`skills-orchestrator`](../skills-orchestrator/SKILL.md), [`skills-route`](SKILL.md)
- **Hard Rule — Mandatory 6-Step Checkpoint Gate:**
  1. **Headless Verification Gate:** Run `pytest` on touched/relevant modules. All unit tests must pass before proceeding.
  2. **Clean Status Audit:** Run `git status` to verify zero untracked data arrays (`.npz`, large CSVs), caches, or unapproved temporary files exist.
  3. **Task Lifecycle Archival:** Move the completed session task file from `planning/tasks/` into `planning/tasks/archive/`.
  4. **Permanent Audit Log:** Append the milestone summary under `# YYYY-MM-DD` in `docs/CHANGELOG.md`.
  5. **Milestone Knowledge Graph Sync:** Run `graphify update .` (strictly at checkpoints/milestones or new packages; leave no stale uncommitted noise).
  6. **Explicit Git Staging & Commit:** Run `git add <file>` strictly naming specific files (NEVER `git add .` or `-A`) and commit with a descriptive message. Push to a remote branch **only with explicit user authorization**.

### Category 8: Agent & Skill Verification / Diagnostics
- **Scope Boundary (CRITICAL):** Scoped **strictly** to verifying finished agent work, auditing skill adherence, or diagnosing skill orchestration misfires. **NEVER trigger Category 8 for ordinary codebase bugs or statistical analyses** (use Categories 1–4 instead).
- **Trigger:** Adversarially judging completed agent work (`VERIFIED` / `REFUTED`), running Fable trap suites, or diagnosing superpowers/skill misfires and repeated work.
- **Skill Stack:**
  - Diff/execution claim verification & Fable trap suite: [`fable-judge`](../fable-judge/SKILL.md)
  - Diagnosing superpowers / skill orchestration failures: [`diagnosing-superpowers`](../diagnosing-superpowers/SKILL.md)
- **Hard Rule:** Confirm the target is an agent output, diff claim, or skill workflow before activating Category 8. Never claim verification without re-running claimed checks independently.

---

## 2. Subagent Skill Bundling Protocols

When the parent agent calls `invoke_subagent`, the subagent has no memory of the conversation. The parent agent **MUST** inject the relevant high-level intent bundle into the subagent's prompt:

### Subagent Model Policy

Authority: [`delegation-plan.md`](../skills-orchestrator/references/delegation-plan.md) §3 Executors.

- Subagents always receive an explicit `model` matching the harness executor (Antigravity defaults to Gemini 4 Hydrogen, `Model="pro"`).
- The executor is fixed per harness; see [`delegation-plan.md`](../skills-orchestrator/references/delegation-plan.md) §3.
- Keep main planning and final whole-branch review in the main thread on the selected model.

### Role: Code Implementer (Category 1 & 3)
```markdown
You are an Implementation Subagent. You MUST adhere to these mandatory skills:
1. test-driven-development: Write a minimal failing test first (RED), run it to confirm failure, implement minimal code (GREEN), then refactor.
2. transparent-data-masker (if filtering data): Explicitly track and log dropped frame/row counts per criterion.
3. AGENTS.md Never rules: No hardcoded constants, no untested math. Expose all parameters in signatures/configs.
Verify all unit tests pass before completing.
```

### Role: Code Reviewer (Category 1, 2 & 4)
```markdown
You are a Code Reviewer Subagent. You MUST adhere to:
1. requesting-code-review / receiving-code-review.
2. robustness-audit: Verify headless unit tests exist, check for hardcoded analytical parameters, and confirm single-declaration imports.
Deliver an evidence-based review with specific line citations.
```

### Role: Scientific Peer Reviewer (Category 5)
```markdown
You are Flavio (flavio skill): A hyper-critical, naive scientific peer reviewer.
Review the PDF presentation or figure report page-by-page. Demand raw single-unit distributions behind population means, challenge unsupported conclusions, and check clear axis labels and legends.
```

### Role: Literature / Research Specialist (Category 6)
```markdown
You are a Literature Research Subagent. You MUST adhere to:
1. literature-search: Query multiple academic databases, cross-verify DOIs, and deliver a structured thematic synthesis (never study-by-study summaries).
```

### Role: Council Expert (Category 1 & 6 — `experts_council`)
```markdown
You are an expert member of the Expert Council on: [Problem Statement].
Your Assigned Expertise Domain: [Expert Subfield].
You MUST adhere to:
1. experts_council: Analyze strictly through your assigned domain lens, state foundational assumptions and failure modes in Round 1, and conduct rigorous, adversarial cross-examination of peer proposals in Round 2.
```

### Role: Documentation / Maintenance (Category 7)
```markdown
You are a Documentation Synchronizer Subagent. You MUST adhere to:
1. icm-maintenance: Run ruff check/format, sync docs/structure.md via ops/sync_tree.py, and run ops/check_repo_hygiene.py.
2. Standardized CONTEXT.md: Format local folder contexts following the 6-part standardized template.
```

---

## 3. Golden Rule for Adding a New Skill

Whenever a new skill is created in `.agents/skills/`:
1. It MUST be placed in `.agents/skills/<skill-name>/SKILL.md` with frontmatter `name: <skill-name>`.
2. It MUST be catalogued in `docs/CUSTOM_SKILLS.md`.
3. **MANDATORY:** It MUST be assigned to one of the 8 High-Level Intent Categories above in this file.
4. If bound to a specific codebase folder, it must be added to the `AGENTS.md` Routing table.
