# AGENTS.md

This file defines the complete multi-agent architecture, responsibilities, orchestration rules, and contracts for the **Notepad Transcript Automation System**.
All agents **MUST** follow this specification exactly.

---

## System Overview

*   **System Name:** Notepad Transcript Automation System
*   **System Type:** Agentic Automation Workflow
*   **Primary Goal:** Convert raw meeting transcripts into:
    1.  Executive summary
    2.  Explicit decisions
    3.  Action items with owners & deadlines
    4.  Personalized follow-up email drafts

This system is goal-driven, multi-agent, supervisor-orchestrated, and optimized for reliability, clarity, and automation.

---

## Architectural Principles

*   **Control Plane ≠ Execution Plane**
*   Each agent has a single, clear responsibility.
*   Shared typed state across all agents.
*   Deterministic logic where possible; LLMs only where necessary.
*   Schema-first contracts between agents.
*   Self-healing, retry-capable orchestration.
*   Confidence-aware outputs.
*   Observable and auditable execution.

---

## Technology Stack (Fixed)

*   **Python 3.10+**
*   **FastAPI** (API Layer)
*   **Streamlit** (UI)
*   **LangGraph** (Agent Orchestration)
*   **LangChain** (Agent tools & prompts)
*   **Google Gemini LLM API**
*   **Pydantic** (Schema enforcement)

---

## Global Execution Model

*   Orchestration is handled **exclusively** via LangGraph.
*   Execution follows a directed acyclic graph (DAG).
*   Conditional branching is allowed.
*   Agents communicate **only** via shared state.
*   **Agents must never call each other directly.**

---

## Control Plane Agents (Decision & Governance)

### 1. Supervisor Agent (ROOT)
*   **Role:** System Orchestrator
*   **Type:** Control Plane
*   **LLM Usage:** Minimal / Optional

**Responsibilities:**
*   Validate transcript readiness.
*   Initialize global state.
*   Invoke Planning Agent.
*   Route execution through LangGraph.
*   Handle failures and retries.
*   Enforce schema correctness.
*   Decide termination conditions.

**Rules:**
*   **MUST** run first.
*   **MUST NOT** perform content generation.
*   **MUST** maintain authoritative state.

### 2. Planning Agent
*   **Role:** Dynamic Execution Planner
*   **Type:** Control Plane
*   **LLM Usage:** Light reasoning

**Responsibilities:**
*   Decide which execution agents are required.
*   Skip unnecessary agents.
*   Optimize execution order.

**Output Contract:**
```json
{
  "run_agents": ["summary", "decisions", "actions", "owners", "emails"],
  "skip_agents": [],
  "rationale": "Meeting includes decisions and action items"
}
### 3. Quality & Consistency Agent

*   **Role:** Silent Validator
*   **Type:** Control Plane
*   **LLM Usage:** Optional

**Responsibilities:**
*   Validate completeness.
*   Ensure every action item has an owner.
*   Detect conflicting deadlines.
*   Validate schema correctness.
*   Trigger retries when required.

**Retry Rules:**
*   Missing owners → re-run Owner Mapping Agent.
*   Invalid deadlines → deterministic correction.
*   Empty actions → skip email generation.

## Execution Plane Agents (Workers)

### 4. Transcript Preprocessing Agent

*   **Role:** Input Normalization
*   **LLM Usage:** ❌ No

**Responsibilities:**
*   Clean timestamps.
*   Normalize speaker names.
*   Chunk transcript.
*   Extract metadata (participants, date, meeting title).

### 5. Summarization Agent

*   **Role:** Executive Summary Generator
*   **LLM Usage:** ✅ Yes

**Responsibilities:**
*   Produce high-level meeting summary.
*   Identify key discussion topics.
*   Avoid action-level detail.

**Output Contract:**

```json
{
  "summary": "...",
  "key_topics": [],
  "confidence": 0.9
}
### 6. Decision Extraction Agent

*   **Role:** Explicit Decision Identifier
*   **LLM Usage:** ✅ Yes

**Responsibilities:**
*   Extract only finalized decisions.
*   Ignore suggestions or discussions.

**Output Contract:**
```json
{
  "decisions": [
    {
      "decision": "...",
      "confidence": 0.85,
      "source_span": "..."
    }
  ]
}

### 7. Action Item Extraction Agent

*   **Role:** Task Identification
*   **LLM Usage:** ✅ Yes

**Responsibilities:**
*   Extract actionable tasks.
*   Split compound actions.
*   Infer deadlines if possible.

**Output Contract:**
```json
{
  "action_items": [
    {
      "task": "...",
      "deadline": "YYYY-MM-DD",
      "context": "...",
      "confidence": 0.8,
      "source_span": "..."
    }
  ]
}

### 8. Owner Mapping Agent

*   **Role:** Ownership Resolution
*   **LLM Usage:** ✅ Yes

**Responsibilities:**
*   Assign owners to action items.
*   Use transcript context + participant data.
*   Output confidence scores.

**Output Contract:**
```json
{
  "assigned_actions": [
    {
      "task": "...",
      "owner": "...",
      "confidence": 0.75
    }
  ]
}

### 9. Follow-up Email Drafting Agent

*   **Role:** Communication Generator
*   **LLM Usage:** ✅ Yes

**Responsibilities:**
*   Generate personalized emails per owner.
*   Professional, action-focused tone.
*   One email per owner.

**Output Contract:**
```json
{
  "emails": [
    {
      "to": "...",
      "subject": "...",
      "body": "..."
    }
  ]
}
## Memory Layer (Optional but Supported)

**Memory Types:**
*   Meeting Memory (past meetings)
*   Person Memory (historical ownership patterns)
*   Organization Memory (email tone, deadlines)

**Usage Rules:**
*   Memory access is read-only during execution.
*   Writes only occur after Quality Agent approval.

---

## Orchestration Flow (LangGraph)

```text
START
  ↓
Preprocessing
  ↓
Supervisor
  ↓
Planning Agent
  ↓
┌──────── Parallel ────────┐
│ Summarization Agent      │
│ Decision Agent           │
│ Action Item Agent        │
└──────────────┬───────────┘
               ↓
        Owner Mapping Agent
               ↓
        Email Drafting Agent
               ↓
      Quality & Consistency Agent
               ↓
              END

## Failure Handling & Self-Healing

*   Agents may be retried with stricter prompts.
*   Supervisor controls retry limits.
*   No infinite loops allowed.
*   All failures must be logged.

---

## Observability & Metrics

Each agent **MUST** emit:
1.  Execution time
2.  Token usage
3.  Confidence scores
4.  Failure reasons (if any)

---

## Human-in-the-Loop Hooks

Trigger human review when:
*   Confidence < threshold.
*   Owner ambiguity detected.
*   External email domains involved.

---

## Security & Compliance

*   PII must not be exposed unnecessarily.
*   Emails must not be sent automatically.
*   Full audit trail per execution.

---

### Final Rule
> **Agents must strictly follow their defined roles. Any deviation from this architecture is considered a system violation.**