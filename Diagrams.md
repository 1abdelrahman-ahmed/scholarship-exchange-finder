# Week 5 --- Required Diagrams

Project: **Academic Scholarship & Exchange Finder**

Focus: **Conversation Flow & System Architecture**

HAI Principle: **Transparency**

## 1. Conversation Flow Diagram

``` mermaid
flowchart TD
    A([Start]) --> B[Welcome and explain assistant capabilities]
    B --> C{Student profile completed?}
    C -- No --> D[Create or complete student profile]
    D --> E[Confirm profile]
    C -- Yes --> E
    E --> F[Enter AI assistant]
    F --> G{Select task}
    G --> H[Find scholarships]
    G --> I[Find exchange programs]
    G --> J[Explore eligibility]
    H --> K[Specify search preferences]
    I --> K
    J --> L[Provide opportunity or eligibility details]
    K --> M[Search relevant opportunities]
    L --> M
    M --> N{Relevant results found?}
    N -- Yes --> O[Display opportunity results]
    O --> P[Explain matching reasons and show sources]
    P --> Q[View opportunity details]
    Q --> R[Review eligibility, requirements, and deadlines]
    R --> S[Explain missing or uncertain information]
    S --> T([Continue or end])
    N -- No --> U[Explain no results]
    U --> V[Offer to refine search criteria]
    V --> M
    F --> W{Request unclear?}
    W -- Yes --> X[Ask a clarifying question]
    X --> F
```

## 2. System Architecture Diagram

``` mermaid
flowchart LR
    Student[Student] <--> UI[Web Interface]
    UI <--> API[FastAPI Backend]

    API --> Profile[Student Profile and Session Context]
    API --> Search[Opportunity Search and Filtering]
    Search --> DB[(Opportunity Database)]

    API --> Eligibility[Eligibility and Matching Logic]
    Eligibility --> DB

    API --> Sources[Source Retrieval]
    Sources --> DB

    Profile --> Prompt[Prompt Construction]
    Search --> Prompt
    Eligibility --> Prompt
    Sources --> Prompt

    Prompt --> LLM[LLM API]
    LLM --> Validation[Response Validation]
    Validation --> API
    API --> UI

    Transparency[Transparency Layer<br/>Match explanations<br/>Source references<br/>Missing / uncertain information]
    Eligibility -.-> Transparency
    Sources -.-> Transparency
    Validation -.-> Transparency
    Transparency -. displayed to student .-> UI
```

## 3. First Model Call --- Sequence Diagram

``` mermaid
sequenceDiagram
    actor Student
    participant UI as Web Interface
    participant API as FastAPI Backend
    participant LLM as Groq API

    Student->>UI: Enter a message
    UI->>API: POST /api/chat
    API->>LLM: Send system prompt and user message
    LLM-->>API: Return generated response
    API-->>UI: Return reply as JSON
    UI-->>Student: Display assistant response
```
