# Janus Architecture Document

## 1. High-Level Architecture Overview

### Business Domain
Janus is a **KYC/KYB (Know Your Customer/Business) verification service** for BukuWarung, an Indonesian fintech platform. It handles identity verification, document validation, and compliance checks for both individual users and businesses.

### Core Responsibilities
- **Identity Verification**: OCR processing of Indonesian ID cards (KTP), face matching, liveness detection
- **Business Verification**: Document validation for business compliance (KYB)
- **Risk Assessment**: Transaction risk scoring and fraud detection
- **Document Management**: Secure storage and retrieval of verification documents
- **Compliance Management**: Multi-tier KYC levels (BASIC, ADVANCE, GOLD)
- **Physical Verification**: Support for manual/physical verification requests

### Expected Scale & Impact
- **Multi-environment deployment**: Development, Staging, Production (Jakarta region)
- **High throughput**: Multiple Kafka consumers with concurrency settings
- **Critical for compliance**: Enables payment services and lending products
- **Multi-tenant capable**: Supports BukuWarung and potentially partner integrations

### Architectural Style
**Hexagonal Architecture (Ports & Adapters)** with event-driven processing
- Clean separation between domain, application, and infrastructure layers
- Event-driven asynchronous processing via Kafka
- RESTful API for synchronous operations
- Multi-module Maven structure

## 2. System Architecture Diagram

```mermaid
graph TB
    subgraph "External Clients"
        Mobile[Mobile App]
        Web[Web App]
        Partner[Partner APIs]
    end

    subgraph "Janus Service"
        subgraph "API Layer"
            REST[REST Controllers<br/>Port: 9030]
            Auth[Auth Interceptor]
        end

        subgraph "Application Core"
            UC[Use Cases]
            Domain[Domain Models]
            Ports[Port Interfaces]
        end

        subgraph "Adapters"
            Persistence[Persistence Adapter<br/>PostgreSQL]
            Cache[Redis Cache]
            Storage[S3 Storage]
            Providers[Provider Clients]
        end

        subgraph "Event Processing"
            KC[Kafka Consumers]
            KP[Kafka Publishers]
        end
    end

    subgraph "External Services"
        subgraph "Identity Providers"
            Iluma[Iluma API<br/>OCR & Face Match]
            Privy[Privy<br/>Liveness]
            Vida[Vida<br/>KYC Liveness]
        end

        subgraph "Internal Services"
            AuthSvc[Auth Service]
            NotifSvc[Notification Service]
            PaymentSvc[Payment Service]
            RiskSvc[Risk Service]
            LoyaltySvc[Loyalty Service]
            BankingSvc[Banking Service]
            AccountingSvc[Accounting Service]
        end

        subgraph "Infrastructure"
            Kafka[Kafka Cluster]
            RDS[(PostgreSQL RDS)]
            Redis[(Redis Cluster)]
            S3[(AWS S3)]
            Firebase[(Firebase)]
            Maps[Google Maps API]
        end
    end

    Mobile --> REST
    Web --> REST
    Partner --> REST
    REST --> Auth
    Auth --> UC
    UC --> Domain
    UC --> Ports
    Ports --> Persistence
    Ports --> Cache
    Ports --> Storage
    Ports --> Providers
    
    Providers --> Iluma
    Providers --> Privy
    Providers --> Vida
    Providers --> AuthSvc
    Providers --> NotifSvc
    Providers --> PaymentSvc
    Providers --> RiskSvc
    Providers --> LoyaltySvc
    Providers --> BankingSvc
    Providers --> AccountingSvc
    Providers --> Maps

    Persistence --> RDS
    Cache --> Redis
    Storage --> S3
    Providers --> Firebase
    
    Kafka --> KC
    KC --> UC
    UC --> KP
    KP --> Kafka
```

## 3. Component Breakdown

### API Layer (`app` module)
**Responsibility**: HTTP endpoint exposure and request handling
- **Controllers**: 20+ REST controllers for different domains (KYC, KYB, Operations, Portal, etc.)
- **Security**: Spring Security with token-based authentication
- **Documentation**: OpenAPI/Swagger integration
- **Key Design**: Controller → Use Case pattern with command objects

### Application Core (`core` module)
**Responsibility**: Business logic and domain modeling
- **Domain Models**: 
  - `Account`: Central aggregate root with KYC/KYB status
  - `Check`: Various verification checks (KTP, Selfie, Liveness, Store)
  - `Attachment`: Document storage metadata
  - `Tenant`: Multi-tenancy support
- **Use Cases**: Service classes implementing business workflows
- **Patterns**: Command pattern, Domain Events, Clean Architecture
- **Invariants**: 
  - Maximum KYC attempts enforcement
  - Status transitions (PENDING → IN_PROGRESS → VERIFIED/REJECTED)
  - Hamming distance validation for biometric matching

### Persistence Layer (`persistence` module)
**Responsibility**: Data access and storage
- **Technologies**: Spring Data JPA, Hibernate, Flyway migrations
- **Database**: PostgreSQL with schema-per-environment
- **Caching**: Redis via Redisson client
- **Design Patterns**: Repository pattern, Entity mappers
- **Key Tables**:
  - `accounts`: User/business accounts
  - `checks`: Verification check records
  - `attachments`: Document metadata
  - `risk_transaction`: Transaction risk data
  - `unprocessed_event_messages`: Failed event tracking

### Provider Layer (`provider` module)
**Responsibility**: External service integrations
- **Communication Style**: 
  - Synchronous: REST clients (Retrofit/OkHttp)
  - Asynchronous: Kafka consumers/producers
- **Key Integrations**:
  - **Iluma**: OCR and face matching
  - **Vida/Privy**: Liveness detection
  - **Internal Services**: Auth, Notification, Payment, Risk
- **Patterns**: Circuit breaker (Failsafe), Retry mechanisms
- **Event Consumers**: 7 Kafka consumer functions with DLQ handling

## 4. Directory & Package Structure

```
janus/
├── app/                    # Spring Boot application & REST API
│   └── com.bukuwarung.janus.app/
│       ├── api/           # REST controllers
│       └── config/        # Spring configuration
├── core/                   # Business logic & domain
│   └── com.bukuwarung.janus/
│       ├── domain/        # Domain entities & value objects
│       ├── application/   # Use cases & services
│       └── constant/      # Business constants
├── persistence/            # Data access layer
│   └── com.bukuwarung.janus.persistence/
│       ├── account/       # Account repository
│       ├── check/         # Check repository
│       └── kafka/         # Event persistence
├── provider/               # External integrations
│   └── com.bukuwarung.janus.provider/
│       ├── iluma/         # Identity verification
│       ├── kafka/         # Event consumers
│       └── auth/          # Authentication client
└── common/                 # Shared utilities
```

### Layering Convention
- **Hexagonal Architecture**: Clear separation of concerns
- **Port/Adapter Pattern**: Interfaces in `core`, implementations in outer layers
- **Dependency Rule**: Dependencies point inward (provider → core ← persistence)

## 5. Dependencies & Technology Stack

### Core Technologies
- **Language**: Java 11
- **Framework**: Spring Boot 2.5.0, Spring Cloud 2020.0.3
- **Build**: Maven multi-module

### Key Libraries
- **Web**: Spring Web MVC, Spring Security
- **Data**: Spring Data JPA, Hibernate, Flyway 8.2.0
- **Messaging**: Spring Cloud Stream, Kafka
- **Caching**: Redisson 3.16.8 (Redis client)
- **HTTP Clients**: OkHttp 3.14.9, Retrofit
- **Utilities**: Lombok, Jackson, Freemarker
- **Monitoring**: Datadog APM, Logbook

### External Services
- **Databases**: PostgreSQL (RDS), Redis Cluster
- **Storage**: AWS S3, Firebase
- **Messaging**: Apache Kafka
- **Identity Verification**: Iluma, Vida, Privy
- **Maps**: Google Maps API
- **Internal**: Auth, Notification, Payment, Risk, Banking services

### Configuration Management
- **Environment-specific**: Dev, Staging, Production configs
- **Secrets**: AWS Secrets Manager, SSM Parameter Store
- **Dynamic Config**: In-app configuration with versioning

## 6. Architectural Strengths & Risks

### Strengths
1. **Clean Architecture**: Clear separation of concerns with hexagonal architecture
2. **Event-Driven Resilience**: Asynchronous processing with retry mechanisms
3. **Multi-tenancy**: Built-in tenant isolation
4. **Comprehensive Testing**: Unit tests for all layers
5. **Observability**: Datadog integration with distributed tracing
6. **Scalability**: Horizontal scaling via container orchestration (ECS/Copilot)

### Potential Risks & Concerns
1. **External Service Dependencies**: Heavy reliance on third-party verification services (Iluma, Vida)
   - *Mitigation needed*: Circuit breakers, fallback mechanisms
2. **Database Coupling**: Direct schema access from application
   - *Consider*: Database abstraction layer or API gateway
3. **Event Processing Complexity**: Multiple Kafka consumers with different configurations
   - *Risk*: Message ordering, duplicate processing
4. **Secret Management**: Large number of secrets across environments
   - *Recommendation*: Centralized secret rotation strategy
5. **Synchronous Dependencies**: Some critical paths depend on multiple synchronous calls
   - *Consider*: Caching strategies, async workflows

### Areas Requiring Special Care
1. **KYC State Management**: Complex state transitions require careful handling
2. **Biometric Data**: Sensitive data handling for face matching and liveness
3. **Retry Logic**: Balance between resilience and duplicate processing
4. **Cache Invalidation**: Redis cache consistency with database
5. **Multi-environment Configuration**: Maintaining consistency across dev/staging/prod

### Scalability Considerations
- **Current Setup**: 512 CPU units, 2-4GB memory per instance
- **Production**: Auto-scaling (2-6 instances) based on CPU/memory
- **Database Connections**: Pool size of 20-70 connections
- **Kafka Concurrency**: 2-3 concurrent consumers per topic

## 7. API Endpoints Overview

### Main API Categories
- **KYC APIs** (`/janus/api/kyc/*`): Identity verification workflows
- **KYB APIs** (`/janus/api/kyb/*`): Business verification workflows
- **Check APIs** (`/janus/api/checks/*`): Various verification checks (face, KTP, liveness)
- **Account APIs** (`/janus/api/accounts/*`): Account management and status
- **Attachment APIs** (`/janus/api/attachments/*`): Document upload and management
- **Operations APIs** (`/janus/api/ops/*`): Administrative operations
- **Portal APIs** (`/janus/api/portal/*`): Partner integration endpoints

## 8. Event-Driven Workflows

### Kafka Topics & Consumers
1. **janus_kyc_doc_validation_event**: Processes KYC document validation
2. **user-trust-payments-transaction-risk-status**: Stores risk transaction data
3. **kyb_ds_model_image_processing_output**: Processes KYB document validation
4. **user-trust-payments-reset-risk-status**: Resets risk transaction status
5. **janus_zoho_events**: Handles Zoho CRM integration
6. **janus_backfill_registrationDate_event**: Backfills registration dates
7. **physical_verification_ds_event_scoring**: Processes physical verification requests

### Event Processing Pattern
```
Kafka Event → Consumer → Use Case → Domain Logic → Persistence → Notification
                  ↓
            Error Handling → Unprocessed Events Table → Retry/DLQ
```

## 9. Security Considerations

### Authentication & Authorization
- Token-based authentication via Auth Service
- API key validation for partner integrations
- Operations endpoints protected with separate tokens

### Data Protection
- Sensitive data encryption in transit (HTTPS/TLS)
- Secrets managed via AWS Secrets Manager
- PII data handling for KYC documents
- Audit logging for compliance

### Compliance
- Multi-tier KYC levels for regulatory compliance
- Document retention policies
- Privacy policy management
- Physical verification for high-risk cases

## 10. Monitoring & Operations

### Observability Stack
- **APM**: Datadog with distributed tracing
- **Logging**: Fluent Bit → Datadog
- **Metrics**: Custom metrics via StatsD
- **Health Checks**: Spring Actuator endpoints

### Operational Tools
- **Deployment**: AWS Copilot, Jenkins CI/CD
- **Container Orchestration**: ECS Fargate
- **Database Migrations**: Flyway
- **Scheduled Jobs**: Spring Scheduler with Shedlock

### Key Metrics to Monitor
- KYC verification success/failure rates
- External service latency (Iluma, Vida)
- Kafka consumer lag
- Database connection pool usage
- Cache hit rates

## 11. Business Flow Diagrams

### 11.1 KYC Verification Flow

```mermaid
sequenceDiagram
    participant User as Mobile/Web User
    participant API as Janus API
    participant UC as Use Case Layer
    participant DB as PostgreSQL
    participant S3 as AWS S3
    participant Iluma as Iluma Provider
    participant Vida as Vida Provider
    participant Kafka as Kafka
    participant Notif as Notification Service

    User->>API: 1. Create Account
    API->>UC: CreateAccountCommand
    UC->>DB: Save Account (PENDING)
    UC-->>User: Account Created

    User->>API: 2. Upload KTP (ID Card)
    API->>UC: ParseKTPCommand
    UC->>S3: Store KTP Image
    UC->>DB: Create KTP Check (PENDING)
    UC->>Iluma: OCR Request
    Iluma-->>UC: OCR Response
    UC->>DB: Update KTP Check Details
    UC-->>User: KTP Uploaded

    User->>API: 3. Upload Selfie
    API->>UC: FaceMatchCommand
    UC->>S3: Store Selfie Image
    UC->>DB: Create Selfie Check (PENDING)
    UC-->>User: Selfie Uploaded

    Note over Kafka: Async Processing
    UC->>Kafka: Publish KYC Doc Validation Event
    Kafka->>UC: Consume Event
    UC->>Iluma: Face Matching Request
    Iluma-->>UC: Face Match Result
    
    alt Face Match Success
        UC->>Vida: Liveness Check
        Vida-->>UC: Liveness Result
        UC->>DB: Update KYC Status (VERIFIED)
        UC->>Notif: Send Success Notification
    else Face Match Failed
        UC->>DB: Update KYC Status (REJECTED)
        UC->>Notif: Send Rejection Notification
    end
    
    Notif-->>User: KYC Result Notification
```

### 11.2 KYB (Business Verification) Flow

```mermaid
sequenceDiagram
    participant Business as Business User
    participant API as Janus API
    participant UC as Use Case Layer
    participant DB as PostgreSQL
    participant S3 as AWS S3
    participant Kafka as Kafka
    participant DS as Data Science Service
    participant Risk as Risk Service

    Business->>API: 1. Upload Business Documents
    loop For each document type
        API->>UC: UploadAttachmentCommand
        UC->>S3: Store Document
        UC->>DB: Create Attachment Record
    end
    UC-->>Business: Documents Uploaded

    Business->>API: 2. Submit KYB
    API->>UC: SubmitKybCommand
    UC->>DB: Update KYB Status (IN_PROGRESS)
    UC->>Kafka: Publish KYB Validation Event
    UC-->>Business: KYB Submitted

    Note over Kafka: Async Document Processing
    Kafka->>DS: Process Documents (ML Model)
    DS->>Kafka: Document Validation Results
    
    Kafka->>UC: Consume Validation Results
    UC->>DB: Update KYB Details
    UC->>Risk: Check Business Risk Score
    Risk-->>UC: Risk Assessment
    
    alt Documents Valid & Low Risk
        UC->>DB: Update KYB Status (VERIFIED)
        UC->>DB: Update Account Tier (ADVANCED_KYC)
    else Documents Invalid or High Risk
        UC->>DB: Update KYB Status (REJECTED)
        UC->>DB: Store Rejection Reasons
    end
    
    UC->>Business: KYB Result Notification
```

### 11.3 Re-KYC Flow

```mermaid
sequenceDiagram
    participant User as User
    participant API as Janus API
    participant UC as Use Case Layer
    participant DB as PostgreSQL
    participant Provider as Iluma/Vida
    participant Notif as Notification Service

    Note over User: KYC Expired/Failed
    
    User->>API: 1. Resubmit KYC Documents
    API->>UC: KycResubmissionCommand
    UC->>DB: Check Previous KYC Status
    UC->>DB: Validate Resubmission Eligibility
    
    alt Eligible for Re-KYC
        UC->>DB: Create Re-KYC Record
        UC->>DB: Copy Previous Valid Documents
        
        User->>API: 2. Upload New Documents
        API->>UC: Process New Documents
        UC->>Provider: Verify Documents
        Provider-->>UC: Verification Result
        
        alt Verification Success
            UC->>DB: Update Re-KYC Status (VERIFIED)
            UC->>DB: Migrate to Primary KYC
            UC->>Notif: Send Success Notification
        else Verification Failed
            UC->>DB: Update Re-KYC Status (REJECTED)
            UC->>DB: Increment Attempt Counter
            
            alt Max Attempts Reached
                UC->>DB: Block Re-KYC
                UC->>Notif: Send Final Rejection
            else More Attempts Available
                UC->>Notif: Send Retry Notification
            end
        end
    else Not Eligible
        UC-->>User: Re-KYC Not Allowed
    end
```

### 11.4 Physical Verification Flow

```mermaid
sequenceDiagram
    participant User as User
    participant API as Janus API
    participant UC as Use Case Layer
    participant DB as PostgreSQL
    participant S3 as AWS S3
    participant Kafka as Kafka
    participant DS as Data Science
    participant Agent as Field Agent
    participant Portal as Portal Service

    User->>API: 1. Request Physical Verification
    API->>UC: RequestPhysicalVerificationCommand
    UC->>S3: Store Supporting Documents
    UC->>DB: Create Physical Verification Request
    UC->>Kafka: Publish Verification Request Event
    UC-->>User: Request Submitted

    Kafka->>DS: Score Physical Verification Request
    DS->>Kafka: Risk Score & Priority
    
    Kafka->>UC: Process Scoring Result
    UC->>DB: Update Request with Score
    UC->>Portal: Create Field Visit Task
    
    Portal->>Agent: Assign Visit Task
    Agent->>Agent: Conduct Physical Visit
    Agent->>Portal: Submit Verification Report
    
    Portal->>API: Update Verification Status
    API->>UC: PhysicallyVerifiedCommand
    UC->>DB: Update Verification Status
    UC->>S3: Store Visit Evidence
    
    alt Verification Success
        UC->>DB: Update Account Status (PHYSICALLY_VERIFIED)
        UC->>DB: Update KYC Tier (GOLD)
    else Verification Failed
        UC->>DB: Update Status (FAILED)
        UC->>DB: Store Failure Reasons
    end
    
    UC->>User: Physical Verification Result
```

### 11.5 Risk Transaction Processing Flow

```mermaid
sequenceDiagram
    participant Payment as Payment Service
    participant Kafka as Kafka
    participant Consumer as Risk Consumer
    participant UC as Use Case Layer
    participant DB as PostgreSQL
    participant Cache as Redis Cache
    participant Risk as Risk Service

    Payment->>Kafka: Publish Transaction Event
    
    Kafka->>Consumer: Consume Risk Transaction
    Consumer->>UC: ProcessRiskTransactionCommand
    
    UC->>Cache: Check Transaction Deduplication
    
    alt Not Duplicate
        UC->>DB: Store Transaction Data
        UC->>Risk: Calculate Risk Score
        Risk-->>UC: Risk Assessment
        
        UC->>DB: Update Risk Status
        UC->>Cache: Cache Transaction ID
        
        alt High Risk Detected
            UC->>DB: Flag Account for Review
            UC->>Kafka: Publish Alert Event
        else Low Risk
            UC->>DB: Update Transaction Count
        end
    else Duplicate Transaction
        UC-->>Consumer: Skip Processing
    end
    
    Note over Kafka: Reset Risk Event
    Kafka->>Consumer: Consume Reset Event
    Consumer->>UC: ResetRiskStatusCommand
    UC->>DB: Reset Risk Counters
    UC->>Cache: Clear Risk Cache
```

### 11.6 Liveness Check Flow

```mermaid
sequenceDiagram
    participant User as User
    participant API as Janus API
    participant UC as Use Case Layer
    participant Config as Config Service
    participant Provider as Provider Selector
    participant Vida as Vida Service
    participant Privy as Privy Service
    participant DB as PostgreSQL

    User->>API: Request Liveness Check
    API->>UC: LivelinessCheckCommand
    
    UC->>Config: Get Provider Config
    Config-->>UC: Provider Settings
    
    UC->>Provider: Select Provider (Vida/Privy)
    
    alt Vida Selected
        Provider->>Vida: Create Liveness Session
        Vida-->>Provider: Session Token
        Provider-->>User: Vida SDK Token
        
        User->>Vida: Complete Liveness Challenge
        Vida->>API: Webhook Callback
        API->>UC: Process Vida Result
    else Privy Selected
        Provider->>Privy: Request Liveness
        Privy-->>Provider: Challenge Data
        Provider-->>User: Privy Instructions
        
        User->>API: Submit Liveness Data
        API->>UC: Process Privy Data
        UC->>Privy: Verify Liveness
        Privy-->>UC: Verification Result
    end
    
    UC->>DB: Update Liveness Check Status
    
    alt Liveness Passed
        UC->>DB: Mark Check SUCCESS
        UC-->>User: Liveness Verified
    else Liveness Failed
        UC->>DB: Mark Check FAILED
        UC-->>User: Liveness Failed - Retry Required
    end
```

### 11.7 Document Collection Flow

```mermaid
sequenceDiagram
    participant Partner as Partner Service
    participant API as Janus API
    participant UC as Use Case Layer
    participant DB as PostgreSQL
    participant S3 as AWS S3
    participant Auth as Auth Service

    Partner->>API: Collect User Documents
    API->>Auth: Validate Partner Token
    Auth-->>API: Token Valid
    
    API->>UC: CollectDataCommand
    UC->>DB: Check User Consent
    
    alt Consent Given
        UC->>DB: Create Data Collection Record
        
        loop For Each Document Type
            UC->>S3: Retrieve Document
            UC->>UC: Apply Privacy Filter
        end
        
        UC->>DB: Log Access Audit
        UC-->>Partner: Document Package
    else No Consent
        UC-->>Partner: Access Denied
    end
```

### 11.8 Notification Flow

```mermaid
sequenceDiagram
    participant UC as Use Case
    participant Event as Event Publisher
    participant Kafka as Kafka
    participant Notif as Notification Service
    participant User as User Device

    UC->>Event: Trigger Notification
    Event->>Kafka: Publish Notification Event
    
    Kafka->>Notif: Consume Event
    
    Notif->>Notif: Select Channel (Push/SMS/Email)
    Notif->>Notif: Apply Template
    Notif->>Notif: Check User Preferences
    
    alt Push Notification
        Notif->>User: Send via Firebase
    else SMS
        Notif->>User: Send via SMS Gateway
    else Email
        Notif->>User: Send via Email Service
    end
    
    User-->>Notif: Delivery Receipt
    Notif->>Kafka: Publish Delivery Status
```

## 12. State Transitions

### KYC Status State Machine

```mermaid
stateDiagram-v2
    [*] --> PENDING: Account Created
    PENDING --> IN_PROGRESS: Documents Uploaded
    IN_PROGRESS --> PROCESSING: Validation Started
    
    PROCESSING --> VERIFIED: All Checks Pass
    PROCESSING --> REJECTED: Checks Failed
    PROCESSING --> MANUAL_REVIEW: Needs Review
    
    MANUAL_REVIEW --> VERIFIED: Approved
    MANUAL_REVIEW --> REJECTED: Denied
    
    REJECTED --> PENDING: Re-KYC Initiated
    VERIFIED --> EXPIRED: Time Limit
    EXPIRED --> PENDING: Renewal Required
    
    VERIFIED --> [*]
    REJECTED --> [*]
```

### Check Status State Machine

```mermaid
stateDiagram-v2
    [*] --> CREATED: Check Initiated
    CREATED --> IN_PROGRESS: Processing Started
    
    IN_PROGRESS --> SUCCESS: Check Passed
    IN_PROGRESS --> FAILED: Check Failed
    IN_PROGRESS --> PENDING_PROVIDER: Awaiting External
    
    PENDING_PROVIDER --> SUCCESS: Provider Success
    PENDING_PROVIDER --> FAILED: Provider Failed
    PENDING_PROVIDER --> TIMEOUT: Provider Timeout
    
    TIMEOUT --> RETRY: Retry Attempt
    RETRY --> IN_PROGRESS: Reprocessing
    
    FAILED --> MANUAL_REVIEW: Flag for Review
    MANUAL_REVIEW --> SUCCESS: Manual Override
    MANUAL_REVIEW --> FAILED: Confirmed Failed
    
    SUCCESS --> [*]
    FAILED --> [*]
```