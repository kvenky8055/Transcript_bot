# 🏗️ System Architecture: Notepad Transcript Automation

> **System Name**: Transcript Bot  
> **Version**: 1.0.0  
> **Architecture Style**: Multi-Agent Supervisor-Worker  
> **Orchestration**: Directed Acyclic Graph (DAG)

---

## 📋 Executive Summary

The **Notepad Transcript Automation System** is an intelligent agentic workflow designed to transform raw meeting transcripts into structured, actionable business intelligence. It employs a **Control Plane / Execution Plane** separation to ensure reliability, scalability, and deterministic control over generative outputs.

The system uses **9 specialized agents** coordinating to produce:
1.  **Executive Summaries**
2.  **Explicit Decisions**
3.  **Action Items with Deadlines**
4.  **Assigned Ownership**
5.  **Personalized Follow-up Emails**

---

## 🧩 High-Level Architecture

The system is orchestrated by a central Supervisor that manages state and routing. Parallel execution is used for independent extraction tasks to minimize latency.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#ffaa00', 'edgeLabelBackground':'#ffffff', 'tertiaryColor': '#fff0f0'}}}%%
graph TD
    subgraph Input
        Method[User / API / File Upload] --> Raw[Raw Transcript]
    end

    Raw --> Pre[<b>Preprocessing Agent</b><br/><i>Normalization & Chunking</i>]

    subgraph "Control Plane (Orchestration)"
        Pre --> Sup[<b>Supervisor Agent</b><br/><i>State & Validation</i>]
        Sup --> Plan[<b>Planning Agent</b><br/><i>Dynamic Routing</i>]
        Plan --> Decision{Router}
        Quality[<b>Quality & Consistency Agent</b><br/><i>Validation & Retries</i>]
    end

    subgraph "Execution Plane (Workers)"
        Decision -->|Parallel| Sum[<b>Summarization</b><br/><i>Gemini 2.0</i>]
        Decision -->|Parallel| Dec[<b>Decision Extraction</b><br/><i>Gemini 2.0</i>]
        Decision -->|Parallel| Act[<b>Action Extraction</b><br/><i>Gemini 2.0</i>]
        
        Act --> Own[<b>Owner Mapping</b><br/><i>Context Analysis</i>]
        Own --> Email[<b>Email Drafting</b><br/><i>Personalized Comms</i>]
    end

    Sum --> Join((Merge))
    Dec --> Join
    Email --> Join

    Join --> Quality
    Quality -->|❌ Validation Failed| Sup
    Quality -->|✅ Pass| Output[<b>Final JSON Output</b>]
    
    style Sup fill:#f9f,stroke:#333,stroke-width:2px
    style Quality fill:#f9f,stroke:#333,stroke-width:2px
    style Output fill:#9f9,stroke:#333,stroke-width:2px
```

---

## 🔄 Sequence Flow

How data moves through the system during a single execution request.

```mermaid
sequenceDiagram
    autonumber
    participant User
    participant API as FastAPI / UI
    participant Sup as Supervisor
    participant Plan as Planning
    participant Workers as Worker Agents
    participant Quality as Quality Agent

    User->>API: POST /process (Transcript)
    API->>Sup: Initialize State
    Sup->>Sup: Validate Input & Metadata
    
    Sup->>Plan: Request Execution Plan
    Plan->>Plan: Analyze Content
    Plan-->>Sup: Execution Strategy (JSON)
    
    rect rgb(240, 248, 255)
        note right of Sup: Parallel Execution Phase
        par Extraction
            Sup->>Workers: Run Summarization
            Sup->>Workers: Extract Decisions
            Sup->>Workers: Extract Actions
        end
    end
    
    Workers-->>Sup: Partial Results
    
    Sup->>Workers: Map Owners to Actions
    Workers-->>Sup: Assigned Actions
    
    Sup->>Workers: Draft Emails
    Workers-->>Sup: Email Drafts
    
    Sup->>Quality: Validate Output Contracts
    
    alt Validation Failed
        Quality-->>Sup: Retry Request (Issues list)
        Sup->>Workers: Re-run with Feedback
    else Pass
        Quality-->>API: Verified Results
    end
    
    API->>User: 200 OK (JSON Response)
```

---

## 💾 Data Model

The system utilizes a strict shared schema (`TranscriptState`) to ensure type safety across agent boundaries.

```mermaid
classDiagram
    class TranscriptState {
        +str raw_transcript
        +TranscriptMetadata metadata
        +List~Decision~ decisions
        +List~ActionItem~ action_items
        +List~Email~ emails
        +bool requires_human_review
    }

    class Decision {
        +str decision
        +float confidence
        +str source_span
    }

    class ActionItem {
        +str task
        +str deadline
        +float confidence
    }

    class AssignedAction {
        +str task
        +str owner
        +float confidence
    }

    class Email {
        +str to
        +str subject
        +str body
    }

    TranscriptState --> Decision : contains
    TranscriptState --> ActionItem : contains
    TranscriptState --> AssignedAction : contains
    TranscriptState --> Email : contains
```

---

## 🛠️ Technology Stack

| Layer | Technology | Usage |
|-------|------------|-------|
| **Core** | Python 3.10+ | Primary language |
| **Orchestration** | LangGraph | State machine & DAG management |
| **LLM** | OpenRouter (Gemini 2.0) | Generative intelligence |
| **Backend** | FastAPI | REST API endpoints |
| **Frontend** | Streamlit | Interactive user interface |
| **Validation** | Pydantic | Schema enforcement & data validation |

---

## 🚀 Key Features

*   **Self-Healing**: The Supervisor can retry failed steps or re-prompt agents if JSON parsing fails.
*   **Confidence Scoring**: Every output includes a confidence metric (0.0 - 1.0).
*   **Human-in-the-Loop**: Flags low-confidence items for manual review in the UI.
*   **Separation of Concerns**: Each agent has a single, well-defined responsibility.
