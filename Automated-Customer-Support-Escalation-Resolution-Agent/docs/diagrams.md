# System Diagrams

## Flowchart

```mermaid
flowchart TD
A[Customer opens portal] --> B{Registered?}
B -- No --> C[Register]
B -- Yes --> D[Login]
C --> D
D --> E[Submit complaint]
E --> F[AI intent detection]
F --> G[Sentiment analysis]
G --> H[Priority prediction]
H --> I[Generate response and solution]
I --> J{Escalation rules matched?}
J -- Yes --> K[Create escalation and notify admin queue]
J -- No --> L[Keep complaint open]
K --> M[Admin assigns support agent]
L --> N[AI chat continues]
N --> O{Resolved?}
O -- No after 2 replies --> K
O -- Yes --> P[Close complaint]
M --> P
```

## Use Case Diagram

```mermaid
flowchart LR
Customer((Customer)) --> Register[Register/Login]
Customer --> Submit[Submit Complaint]
Customer --> Chat[Use AI Chat]
Customer --> Track[Track Status]
Customer --> History[View History]
Admin((Admin)) --> View[View Complaints]
Admin --> Filter[Search/Filter]
Admin --> Assign[Assign Agent]
Admin --> Update[Update Status]
Admin --> Reports[Download Reports]
Admin --> Analytics[View Analytics]
AI((AI Engine)) --> Intent[Detect Intent]
AI --> Sentiment[Analyze Sentiment]
AI --> Priority[Predict Priority]
AI --> Response[Generate Response]
AI --> Escalate[Recommend Escalation]
```

## ER Diagram

```mermaid
erDiagram
USERS ||--o{ COMPLAINTS : submits
COMPLAINTS ||--o{ CHAT_HISTORY : contains
COMPLAINTS ||--o{ ESCALATIONS : triggers
SUPPORT_AGENTS ||--o{ COMPLAINTS : assigned_to
ADMIN ||--o{ COMPLAINTS : manages
USERS { int id string name string email string password_hash string created_at }
COMPLAINTS { int id string complaint_id int user_id string category string subject string description string intent string sentiment string priority string ai_priority string status int assigned_agent_id int ai_reply_count string created_at string updated_at }
CHAT_HISTORY { int id int complaint_id string sender string message string created_at }
SUPPORT_AGENTS { int id string name string email string department int available }
ESCALATIONS { int id int complaint_id string reason string status string escalated_at string resolved_at }
ADMIN { int id string username string password_hash string created_at }
```

## DFD Level 0

```mermaid
flowchart LR
Customer -->|Complaint and chat| System[Automated Support System]
System -->|AI response and status| Customer
Admin -->|Assignment and updates| System
System -->|Reports and analytics| Admin
System --> DB[(SQLite Database)]
System --> AI[AI/NLP Engine]
```

## DFD Level 1

```mermaid
flowchart TD
Customer --> P1[1. Authentication]
P1 --> D1[(Users)]
Customer --> P2[2. Complaint Intake]
P2 --> D2[(Complaints)]
P2 --> P3[3. AI Analysis]
P3 --> D3[(Chat History)]
P3 --> P4[4. Escalation Check]
P4 --> D4[(Escalations)]
Admin --> P5[5. Admin Management]
P5 --> D2
P5 --> D5[(Support Agents)]
P5 --> P6[6. Reports and Analytics]
P6 --> Admin
```

## Sequence Diagram

```mermaid
sequenceDiagram
participant C as Customer
participant F as Flask App
participant AI as AI Engine
participant DB as SQLite
participant A as Admin
C->>F: Submit complaint
F->>AI: Analyze text
AI-->>F: Intent, sentiment, priority, response
F->>DB: Save complaint and chat
F->>F: Apply escalation rules
alt Escalated
F->>DB: Save escalation
A->>F: View escalated queue
A->>DB: Assign agent/update status
end
F-->>C: Show response and status
```

## Class Diagram

```mermaid
classDiagram
class User { id name email password_hash created_at }
class Complaint { id complaint_id category subject description intent sentiment priority status create() updateStatus() }
class ChatHistory { id complaint_id sender message created_at }
class SupportAgent { id name email department available }
class Escalation { id complaint_id reason status escalated_at resolved_at }
class AIEngine { detect_intent() analyze_sentiment() predict_priority() generate_auto_response() suggest_solution() }
class Admin { id username password_hash }
User "1" --> "many" Complaint
Complaint "1" --> "many" ChatHistory
Complaint "1" --> "many" Escalation
SupportAgent "1" --> "many" Complaint
AIEngine --> Complaint
Admin --> Complaint
```
