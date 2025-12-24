# EDC Adapter Architecture Documentation

## 1. High-Level Architecture Overview

### Business Domain
The EDC (Electronic Data Capture) Adapter is a **payment processing gateway service** that facilitates financial transactions between Buku Warung's ecosystem and external banking networks. The system serves as an intermediary for ATM/POS-like operations including balance inquiries, fund transfers, and cash withdrawals.

### Core Problem & Solution
**Problem**: Buku Warung needed a unified interface to process financial transactions across multiple banking switchers while maintaining transaction integrity, security, and audit trails.

**Solution**: A hexagonal architecture service that abstracts banking protocol complexities (ISO 8583) and provides RESTful APIs for transaction processing with robust error handling, timeout management, and comprehensive logging.

### Primary Use Cases
- **Balance Inquiry**: Check account balances across multiple bank networks
- **Fund Transfer**: Execute inter-bank and intra-bank transfers (inquiry + posting)
- **Cash Withdrawal**: Process ATM-style cash withdrawals
- **Transaction History**: Query and audit transaction records
- **Network Management**: Handle working key exchanges and network status
- **Merchant Validation**: Authenticate and authorize transaction requests

### System Scale & Business Impact
- **Multi-tenant**: Supports Buku Warung and Nusacita merchants
- **Production Payment System**: Critical financial infrastructure requiring high reliability
- **Multiple Banking Networks**: Integrates with AJ, NOBU, RINTIS, and AJ_NUSACITA switchers
- **Async Processing**: Handles timeout scenarios with automatic reversals
- **Audit Compliance**: Complete transaction traceability and status tracking

### Architectural Style
**Hexagonal (Ports & Adapters) Architecture** with clean separation of concerns:
- Domain-driven core business logic
- Adapter-based external integrations  
- Event-driven asynchronous processing
- Command Query Responsibility Segregation (CQRS) patterns

---

## 2. System Architecture Diagram

```mermaid
graph TB
    subgraph "Client Applications"
        MA[Mobile App]
        POS[POS Terminal]
        WEB[Web Dashboard]
    end

    subgraph "EDC Adapter Service"
        subgraph "API Layer (Adapters/API)"
            TC[Transfer Controller]
            BC[Balance Controller]
            NC[Network Controller]
            OC[Operations Controller]
            THC[Transaction History Controller]
        end

        subgraph "Application Layer (Core)"
            TU[Transfer UseCase]
            BU[Balance UseCase]
            NU[Network UseCase]
            MU[Merchant Validation UseCase]
            THU[Transaction History UseCase]
        end

        subgraph "Domain Layer (Core)"
            TD[Transfer Domain]
            BD[Balance Domain]
            ED[Events Domain]
            Auth[Authentication]
            Val[Validation Rules]
        end

        subgraph "Infrastructure Adapters"
            subgraph "Provider Layer"
                BBW[BBW Client]
                Mock[Mock Client]
                Kafka[Kafka Producer]
                Notif[Notification Client]
            end

            subgraph "Persistence Layer"
                DB[(PostgreSQL)]
                Cache[Caffeine Cache]
                Migrate[Flyway Migrations]
            end
        end
    end

    subgraph "External Systems"
        subgraph "Banking Networks"
            AJ[AJ Switcher]
            NOBU[NOBU Switcher]
            RINTIS[RINTIS Switcher]
            AJ_NUSA[AJ Nusacita]
        end

        subgraph "Internal Services"
            PS[Payment Service]
            JS[Janus Service]
            NS[Notification Service]
        end

        subgraph "Infrastructure"
            KafkaBroker[Kafka Cluster]
            Slack[Slack API]
        end
    end

    %% Client to API Layer
    MA --> TC
    POS --> BC
    WEB --> THC

    %% API to Application Layer
    TC --> TU
    BC --> BU
    NC --> NU
    OC --> TU
    THC --> THU

    %% Application to Domain
    TU --> TD
    BU --> BD
    TU --> Auth
    BU --> Val

    %% Application to Infrastructure
    TU --> BBW
    BU --> BBW
    NU --> BBW
    TU --> DB
    BU --> DB
    TU --> Kafka

    %% Provider to External Systems
    BBW -.->|ISO 8583| AJ
    BBW -.->|ISO 8583| NOBU
    BBW -.->|ISO 8583| RINTIS
    BBW -.->|ISO 8583| AJ_NUSA
    
    Kafka --> KafkaBroker
    Notif --> NS
    TU --> PS
    MU --> JS
    Notif --> Slack

    %% Data Flow
    DB --> Migrate
    TU --> Cache
    BU --> Cache

    classDef controller fill:#e1f5fe
    classDef usecase fill:#f3e5f5
    classDef domain fill:#fff3e0
    classDef adapter fill:#e8f5e8
    classDef external fill:#ffebee

    class TC,BC,NC,OC,THC controller
    class TU,BU,NU,MU,THU usecase
    class TD,BD,ED,Auth,Val domain
    class BBW,Mock,Kafka,Notif,DB,Cache adapter
    class AJ,NOBU,RINTIS,AJ_NUSA,PS,JS,NS,KafkaBroker,Slack external
```

---

## 3. Detailed Transaction Flows

### 3.1 Balance Inquiry Flow

```mermaid
sequenceDiagram
    participant Client as Mobile App/POS
    participant API as Balance Controller
    participant UseCase as Balance UseCase
    participant Auth as Merchant Validation
    participant Cache as Cache Layer
    participant BBW as BBW Client
    participant Switcher as Banking Network
    participant DB as PostgreSQL
    participant Kafka as Event Bus

    Client->>API: POST /balance/inquiry/{accountId}
    Note over API: Headers: auth token, user info, device info
    
    API->>Auth: Validate merchant & device
    Auth-->>API: Validation result
    
    API->>UseCase: Execute balance inquiry
    
    UseCase->>Cache: Check cached balance
    alt Cache Hit
        Cache-->>UseCase: Return cached balance
    else Cache Miss
        UseCase->>DB: Create balance inquiry record
        DB-->>UseCase: Record created with ID
        
        UseCase->>BBW: Convert to ISO 8583 message
        BBW->>Switcher: Send balance inquiry (MTI 0200)
        
        alt Success Response
            Switcher-->>BBW: Balance response (MTI 0210)
            BBW-->>UseCase: Parse ISO response
            UseCase->>DB: Update record with balance & status
            UseCase->>Cache: Store balance in cache
            UseCase->>Kafka: Publish success event
        else Timeout/Error
            BBW-->>UseCase: Timeout exception
            UseCase->>DB: Update record with error status
            UseCase->>Kafka: Publish failure event
        end
    end
    
    UseCase-->>API: Return balance response
    API-->>Client: HTTP 200 with balance info

    Note over Client,Kafka: Async event processing for analytics
```

### 3.2 Fund Transfer Flow (Two-Phase: Inquiry + Posting)

```mermaid
sequenceDiagram
    participant Client as Mobile App
    participant API as Transfer Controller
    participant UseCase as Transfer UseCase
    participant Auth as Merchant Validation
    participant BBW as BBW Client
    participant Switcher as Banking Network
    participant DB as PostgreSQL
    participant Kafka as Event Bus
    participant Notif as Notification Service

    %% Phase 1: Transfer Inquiry
    Client->>API: POST /transfer/inquiry/{accountId}
    API->>Auth: Validate merchant
    Auth-->>API: Validation OK
    
    API->>UseCase: Execute transfer inquiry
    UseCase->>DB: Create inquiry_transfer record
    DB-->>UseCase: Record created
    
    UseCase->>BBW: Convert to ISO 8583 (MTI 0200)
    BBW->>Switcher: Send transfer inquiry
    
    alt Success
        Switcher-->>BBW: Inquiry response (MTI 0210)
        BBW-->>UseCase: Parse response
        UseCase->>DB: Update record with inquiry result
        UseCase-->>API: Return inquiry response
        API-->>Client: HTTP 200 with transfer details
    else Timeout
        BBW-->>UseCase: Timeout exception
        UseCase->>DB: Update status to failed
        UseCase-->>API: Return timeout error
        API-->>Client: HTTP 422 with error
    end

    %% Phase 2: Transfer Posting (if inquiry successful)
    Client->>API: POST /transfer/posting/{accountId}
    API->>UseCase: Execute transfer posting
    UseCase->>DB: Create transfer_posting record
    
    UseCase->>BBW: Convert to ISO 8583 (MTI 0200)
    BBW->>Switcher: Send transfer posting
    
    alt Success
        Switcher-->>BBW: Posting response (MTI 0210)
        BBW-->>UseCase: Parse response
        UseCase->>DB: Update record with final status
        UseCase->>Kafka: Publish transaction success event
        UseCase-->>API: Return posting response
        API-->>Client: HTTP 200 with confirmation
        
        Kafka->>Notif: Process success event
        Notif->>Client: Push notification
    else Timeout/Error
        BBW-->>UseCase: Timeout exception
        UseCase->>UseCase: Initiate automatic reversal
        
        par Reversal Process
            UseCase->>BBW: Send reversal request (MTI 0400)
            BBW->>Switcher: Reversal message
            Switcher-->>BBW: Reversal response (MTI 0410)
        and Update Records
            UseCase->>DB: Update status to PENDING
            UseCase->>Kafka: Publish timeout event
        end
        
        UseCase-->>API: Return timeout response with PENDING status
        API-->>Client: HTTP 200 with PENDING status
    end

    Note over Client,Notif: Background status checking via scheduler
```

### 3.3 Network Management & Working Key Exchange Flow

```mermaid
sequenceDiagram
    participant Scheduler as Key Refresh Scheduler
    participant UseCase as Network Management UseCase
    participant BBW as BBW Client
    participant Switcher as Banking Network
    participant DB as Working Key Store
    participant Slack as Slack Notifications

    Note over Scheduler: Runs every 6 hours (configurable)
    
    Scheduler->>UseCase: Check working key expiry
    UseCase->>DB: Query current working key
    DB-->>UseCase: Return key & last refresh time
    
    alt Key Needs Refresh
        UseCase->>BBW: Initiate key exchange
        BBW->>Switcher: Send key exchange request (MTI 0800)
        
        alt Successful Key Exchange
            Switcher-->>BBW: Key exchange response (MTI 0810)
            BBW-->>UseCase: New working key
            UseCase->>DB: Store new working key
            UseCase->>Slack: Send success notification
        else Key Exchange Failed
            Switcher-->>BBW: Error response
            BBW-->>UseCase: Key exchange failed
            UseCase->>UseCase: Retry with exponential backoff
            UseCase->>Slack: Send failure alert
        end
    else Key Still Valid
        UseCase->>Scheduler: Key refresh not needed
    end

    Note over Scheduler,Slack: Manual key refresh available via /ops endpoints
```

### 3.4 Transaction Status Monitoring Flow

```mermaid
sequenceDiagram
    participant Scheduler as Check Status Scheduler
    participant Service as Transaction History Service
    participant DB as PostgreSQL
    participant BBW as BBW Client
    participant Switcher as Banking Network
    participant Notif as Notification Service

    Note over Scheduler: Runs every 5 minutes
    
    Scheduler->>Service: Check pending transactions
    Service->>DB: Query transactions with PENDING status
    DB-->>Service: Return pending transactions list
    
    loop For each pending transaction
        Service->>BBW: Send status inquiry (MTI 0200)
        BBW->>Switcher: Check transaction status
        
        alt Transaction Completed
            Switcher-->>BBW: Status response (success)
            BBW-->>Service: Transaction successful
            Service->>DB: Update status to COMPLETED
            Service->>Notif: Send success notification
        else Transaction Failed
            Switcher-->>BBW: Status response (failed)
            BBW-->>Service: Transaction failed
            Service->>DB: Update status to FAILED
            Service->>Notif: Send failure notification
        else Still Processing
            Switcher-->>BBW: Still processing
            BBW-->>Service: Keep as pending
            Service->>DB: Update last_checked timestamp
        end
    end

    Note over Scheduler,Notif: Prevents stuck transactions and provides user feedback
```

### 3.5 Error Handling & Circuit Breaker Flow

```mermaid
flowchart TD
    A[Incoming Request] --> B{Circuit Breaker State}
    
    B -->|CLOSED| C[Execute Request]
    B -->|OPEN| D[Return Fast Fail]
    B -->|HALF_OPEN| E[Allow Limited Requests]
    
    C --> F{Request Success?}
    F -->|Success| G[Reset Failure Count]
    F -->|Failure| H[Increment Failure Count]
    
    H --> I{Failure Threshold Reached?}
    I -->|Yes| J[Open Circuit Breaker]
    I -->|No| K[Continue Normal Operation]
    
    E --> L{Test Request Success?}
    L -->|Success| M[Close Circuit Breaker]
    L -->|Failure| N[Keep Circuit Open]
    
    J --> O[Wait Duration Expires]
    O --> P[Switch to Half-Open]
    P --> E
    
    G --> Q[Return Success Response]
    D --> R[Return Circuit Breaker Error]
    M --> Q
    N --> R
    K --> C
    
    style J fill:#ffcdd2
    style M fill:#c8e6c9
    style D fill:#ffcdd2
    style R fill:#ffcdd2
    style Q fill:#c8e6c9
```

---

## 4. Component Breakdown

### 4.1 API Layer (`adapters/api`)
**Responsibility**: REST API controllers handling HTTP requests/responses
- **Controllers**: Transfer, Balance, Network, Operations, Transaction History
- **Key Features**:
  - Request validation using Jakarta Bean Validation
  - Global exception handling with `@ControllerAdvice`
  - Authentication via Bearer tokens and `X-Ops-Token`
  - Version-based routing logic (Nobu vs legacy logic)

### 4.2 Application Layer (`core/application`)
**Responsibility**: Business use cases and orchestration logic
- **Use Cases**: Implement business operations (Transfer, Balance Inquiry, etc.)
- **Command Pattern**: Encapsulates request parameters in command objects
- **Service Classes**: Coordinate between domain logic and external adapters
- **Design Pattern**: Command-Query Segregation with clear input/output ports

### 4.3 Domain Layer (`core/domain`)
**Responsibility**: Core business logic and domain models
- **Entities**: Transfer, Balance, Authentication, Transaction History
- **Value Objects**: Amount, CardNumber, BankCode, ResponseCode
- **Enums**: TransactionStatus, Switcher, ResponseCodeMapping
- **Business Rules**: Validation logic, state transitions, invariants
- **Pure Functions**: No external dependencies, testable in isolation

### 4.4 Provider Layer (`adapters/provider`)
**Responsibility**: External system integrations
- **BBW Client**: ISO 8583 message handling with TCP/HTTP protocols
- **Payment Service**: Merchant metadata and user validation
- **Janus Service**: KYC status verification
- **Kafka Producer**: Asynchronous event publishing
- **Notification Service**: Push notifications and Slack alerts
- **Design Patterns**: Circuit Breaker, Retry with Exponential Backoff

### 4.5 Persistence Layer (`adapters/persistence`)
**Responsibility**: Data storage and retrieval
- **Entities**: JPA entities with proper mapping
- **Repositories**: Spring Data JPA with custom queries
- **Migrations**: Flyway-managed schema versioning
- **Optimizations**: Strategic indexing, JSONB fields for metadata
- **Database Functions**: Stored procedures for complex transaction history queries

### 4.6 Common Layer (`common`)
**Responsibility**: Shared utilities and cross-cutting concerns
- **Exceptions**: Custom exception hierarchy with error codes
- **DTOs**: Data transfer objects for API boundaries  
- **Utils**: Date utilities, JSON parsing, validation helpers
- **Constants**: Application-wide constants and configurations

---

## 5. Directory & Package Structure

```
edc-adapter/
├── app/                           # Main application entry point
│   ├── src/main/java/            # Spring Boot application configuration
│   └── src/main/resources/       # Application configuration (application.yml)
├── adapters/
│   ├── api/                      # HTTP REST controllers
│   │   └── src/main/java/com/bukuwarung/edcadapter/api/
│   │       ├── controller/       # REST endpoint implementations
│   │       ├── auth/            # Authentication filters
│   │       ├── config/          # Web configuration
│   │       └── exceptionHandler/# Global error handling
│   ├── persistence/              # Data persistence layer
│   │   └── src/main/
│   │       ├── java/            # JPA entities, repositories
│   │       └── resources/db/migration/  # Flyway SQL migrations
│   └── provider/                 # External service integrations
│       └── src/main/java/com/bukuwarung/edcadapter/provider/
│           ├── client/          # External service clients
│           ├── events/          # Kafka event publishing
│           └── message/         # ISO 8583 message converters
├── core/                         # Domain and application logic
│   └── src/main/java/com/bukuwarung/edcadapter/
│       ├── application/port/    # Use cases, service interfaces
│       ├── domain/             # Business entities and logic
│       ├── config/             # Core configuration
│       └── utils/              # Domain utilities
├── common/                       # Shared utilities
│   └── src/main/java/com/bukuwarung/edcadapter/common/
│       ├── dto/                # Data transfer objects
│       ├── exceptions/         # Custom exception classes
│       ├── utils/              # Utility functions
│       └── configs/            # Common configurations
└── mock-server/                  # Testing mock server
```

### Package Conventions
- **Inbound Ports**: `application.port.in.*` - Use case interfaces
- **Outbound Ports**: `application.port.out.*` - External service interfaces  
- **Domain Models**: `domain.*` - Business entities and value objects
- **Adapters**: `adapters.*` - Infrastructure implementations
- **Configuration**: `*Config.java` - Spring configuration classes

---

## 6. Dependencies & Technology Stack

### Core Framework
- **Java 17**: Target/source compatibility
- **Spring Boot 3.2.2**: Web framework, dependency injection, auto-configuration
- **Spring Data JPA**: ORM and repository pattern
- **Spring Cloud OpenFeign 4.1.1**: HTTP client for external services
- **Spring Kafka 3.3.3**: Asynchronous event publishing

### Database & Persistence
- **PostgreSQL 42.7.1**: Primary database with JSONB support
- **Flyway 10.7.1**: Database migration management
- **HikariCP**: Connection pooling (via Spring Boot)
- **Hypersistence Utils 3.7.3**: Hibernate performance optimizations

### Message Processing
- **j8583 2.0.0**: ISO 8583 financial message parsing
- **JReactive8583 1.4.1**: Reactive ISO 8583 processing with Netty

### Caching & Performance  
- **Caffeine 3.1.8**: In-memory caching
- **Spring Cache**: Cache abstraction

### Resilience & Monitoring
- **Resilience4j 3.0.0**: Circuit breaker pattern
- **Spring Boot Actuator**: Health checks and metrics
- **Logback + Logstash Encoder**: Structured JSON logging

### Security & Configuration
- **Jakarta Validation 3.1.0**: Request validation
- **AWS Secrets Manager JDBC 2.0.2**: Database credential management
- **Environment-based Configuration**: Extensive use of environment variables

### Code Quality & Testing
- **Spotless 6.25.0**: Code formatting with Google Java Format
- **JUnit 5**: Unit and integration testing
- **Mockito**: Mocking framework
- **Testcontainers**: Integration testing with real PostgreSQL
- **JaCoCo**: Code coverage analysis

---

## 7. Data Flow Patterns

### 7.1 Request Processing Pattern
```mermaid
graph LR
    A[HTTP Request] --> B[Controller Validation]
    B --> C[Authentication Filter]
    C --> D[Use Case Execution]
    D --> E[Domain Logic]
    E --> F[External Service Call]
    F --> G[Persistence Operation]
    G --> H[Event Publishing]
    H --> I[Response Mapping]
    I --> J[HTTP Response]
    
    K[Global Exception Handler] -.-> J
    D -.-> K
    E -.-> K
    F -.-> K
```

### 7.2 Event-Driven Processing
```mermaid
graph TD
    A[Transaction Event] --> B{Event Type}
    B -->|Success| C[Update Analytics]
    B -->|Failure| D[Send Alert]
    B -->|Timeout| E[Schedule Retry]
    
    C --> F[Kafka Topic]
    D --> G[Slack Notification]
    E --> H[Background Scheduler]
    
    F --> I[Analytics Service]
    G --> J[Operations Team]
    H --> K[Status Check Job]
```

---

## 8. Architectural Strengths & Risks

### Strengths

#### 1. **Clean Architecture Implementation**
- **Clear Separation**: Domain logic isolated from infrastructure concerns
- **Testability**: Pure domain functions with no external dependencies
- **Maintainability**: Changes to external systems don't affect core business logic

#### 2. **Robust Error Handling & Resilience**
- **Timeout Management**: Configurable timeouts for each transaction type
- **Automatic Reversal**: Failed transactions trigger compensating reversal requests
- **Circuit Breakers**: Prevent cascading failures to external services
- **Comprehensive Logging**: Full audit trail with correlation IDs

#### 3. **Data Integrity & Consistency**
- **Transaction Management**: Proper Spring `@Transactional` boundaries
- **Idempotency**: Transaction tracking prevents duplicate processing
- **Audit Trail**: Complete transaction history with status tracking
- **Database Constraints**: Proper indexing and foreign key relationships

#### 4. **Scalability & Performance**
- **Asynchronous Processing**: Non-blocking operations for long-running tasks
- **Connection Pooling**: Optimized database connection management
- **Caching Strategy**: Strategic caching of frequently accessed data
- **Pagination**: Large result sets handled efficiently

### Risks & Areas for Improvement

#### 1. **Complexity Risks**
- **Multi-Switcher Logic**: Complex routing logic based on app versions and merchant types
- **ISO 8583 Message Handling**: Financial protocol complexity requires deep expertise
- **Configuration Drift**: Extensive environment-based configuration may lead to inconsistencies

#### 2. **Performance Bottlenecks**
- **Database Queries**: Complex transaction history queries may become slow at scale
- **External Service Dependencies**: Heavy reliance on external banking networks
- **Memory Usage**: Large JSONB fields for ISO messages could impact memory

#### 3. **Operational Concerns**
- **Monitoring Gaps**: Limited observability into external banking network performance
- **Key Management**: Working key rotation logic requires careful operational procedures
- **Error Recovery**: Some timeout scenarios may require manual intervention

#### 4. **Technical Debt Areas**
- **Legacy Support**: Maintaining compatibility with older app versions adds complexity
- **Code Duplication**: Some conversion logic could be consolidated
- **Test Coverage**: Integration tests with real banking networks are limited

---

## 9. Key Configuration Points

### 9.1 Database Configuration
```yaml
spring:
  datasource:
    url: ${EDC_ADAPTER_DB_URL}
    hikari:
      minimumIdle: 15
      maximumPoolSize: ${MAX_POOL_SIZE:50}
      idleTimeout: 30000
```

### 9.2 Banking Network Timeouts
```yaml
bbw:
  timeout:
    balance-inquiry: ${BALANCE_INQUIRY_TIMEOUT:65000}
    transfer-inquiry: ${TRANSFER_INQUIRY_TIMEOUT:65000}
    transfer-posting:
      minor-banks: ${TRANSFER_POSTING_MINOR_BANKS_TIMEOUT:65000}
      major-banks: ${TRANSFER_POSTING_MAJOR_BANKS_TIMEOUT:65000}
```

### 9.3 Circuit Breaker Configuration
```yaml
resilience4j:
  circuitbreaker:
    instances:
      PaymentServiceCircuitBreaker:
        slidingWindowSize: ${PAYMENTSERVICE_CB_SLIDING_WINDOW_SIZE:100}
        minimumNumberOfCalls: ${PAYMENTSERVICE_CB_MINIMUM_NUMBER_CALLS:100}
        failureRateThreshold: ${PAYMENTSERVICE_CB_FAILURE_RATE_THRESHOLD:50}
```

---

## 10. Recommended Improvements

### 10.1 Short Term (1-3 months)
1. **Enhanced Monitoring**: Add distributed tracing with correlation IDs
2. **Performance Optimization**: Implement database query optimization
3. **Documentation**: Expand operational runbooks and API documentation
4. **Security Hardening**: Implement secrets rotation automation

### 10.2 Medium Term (3-6 months)
1. **Testing Strategy**: Increase integration test coverage with mock banking scenarios
2. **Observability**: Implement business metrics and alerting
3. **Performance**: Database connection pool tuning and query optimization
4. **Reliability**: Enhanced error recovery mechanisms

### 10.3 Long Term (6-12 months)
1. **Architecture Evolution**: Consider event sourcing for better audit trails
2. **Scalability**: Implement horizontal scaling strategies
3. **Modernization**: Upgrade to newer Spring Boot versions
4. **Integration**: Standardize banking network integration patterns

---

This architecture enables Buku Warung to process financial transactions reliably while maintaining clean separation of concerns, comprehensive error handling, and audit compliance required for payment processing systems.