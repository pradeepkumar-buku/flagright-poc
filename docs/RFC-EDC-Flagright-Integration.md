# RFC: Real-Time Fraud & Compliance Integration for EDC Adapter Service

## Title Page

**RFC Title:** Real-Time Transaction Screening Integration with Flagright for EDC Adapter Service  
**RFC Number:** RFC-2025-001  
**Author(s):** Principal Backend Architecture Team  
**Status:** Draft  
**Date:** December 22, 2025  
**Version:** 1.0  

**Reviewers:**
- Architecture Review Board
- Security & Compliance Team
- Payments Engineering Team
- Risk Management
- Product Operations

---

## 1. Executive Summary

### 1.1 Purpose
BukuWarung is integrating Flagright's real-time compliance and fraud detection platform into the EDC Adapter Service to enable automated transaction screening, regulatory compliance, and fraud prevention across all payment processing channels.

### 1.2 Business & Regulatory Drivers
- **Regulatory Compliance:** Meet Bank Indonesia's requirements for real-time transaction monitoring and AML compliance
- **Fraud Prevention:** Reduce fraud losses by 40% through real-time decisioning
- **Operational Efficiency:** Automate manual review processes currently causing 2-3 hour delays
- **Market Expansion:** Enable entry into high-risk merchant categories with adequate controls

### 1.3 High-Level Solution
Integration of Flagright APIs into the EDC Adapter's hexagonal architecture, intercepting transactions at the domain layer for real-time screening while maintaining sub-500ms latency targets for synchronous flows.

### 1.4 Expected Outcomes
- **Real-time fraud detection** on 100% of transactions
- **Automated compliance checks** reducing manual reviews by 85%
- **Complete audit trail** for regulatory reporting
- **Minimal latency impact** (<100ms added to transaction processing)

---

## 2. Problem Statement

### 2.1 Current Gaps
- **Batch Processing Lag:** Fraud detection occurs 6-24 hours post-transaction
- **Manual Review Bottleneck:** 15% of transactions require manual compliance review
- **Limited Risk Signals:** Only basic velocity checks without behavioral analysis
- **Regulatory Exposure:** Lack of real-time AML screening for cross-border transfers

### 2.2 System Limitations
- **No Real-Time Decisioning:** Current batch systems cannot prevent fraudulent transactions
- **Fragmented Risk Data:** KYC (Janus) and transaction data not correlated in real-time
- **Reactive Approach:** Fraud identified only after financial loss occurs
- **Compliance Gaps:** Unable to block sanctioned entities in real-time

### 2.3 Risk Assessment
- **Financial Risk:** $2.3M annual fraud losses
- **Regulatory Risk:** Potential fines up to $10M for non-compliance
- **Operational Risk:** Manual processes not scalable with 40% YoY growth
- **Reputational Risk:** Merchant churn due to fraud incidents

---

## 3. Goals & Non-Goals

### 3.1 Goals
1. **Real-time fraud & compliance decisioning** within transaction flow
2. **Sub-100ms latency addition** to existing EDC processing times
3. **Zero disruption** to existing ISO 8583 message flows
4. **Complete auditability** of all risk decisions
5. **Graceful degradation** with fallback to allow-list mode
6. **Progressive rollout** capability with feature flags
7. **Unified risk scoring** across all transaction types

### 3.2 Non-Goals
1. **Replacing payment routing logic** - EDC Adapter remains authoritative
2. **UI/Dashboard changes** - Using Flagright's console for operations
3. **Historical data backfill** - Only forward-looking transactions
4. **Merchant onboarding changes** - KYC remains with Janus
5. **Settlement process modifications** - Accounting service unchanged
6. **Batch reporting replacement** - Existing reports continue

---

## 4. Scope of Integration

### 4.1 Transaction Types in Scope

| Transaction Type | Flagright Check | Timing | Decision Impact |
|-----------------|-----------------|---------|-----------------|
| Balance Inquiry | User verification only | Pre-processing | Block if user flagged |
| Transfer Inquiry | Full verification | Real-time | Block/Flag high-risk |
| Transfer Posting | Full verification + limits | Real-time | Block/Flag/Allow |
| Cash Withdrawal | Velocity + fraud checks | Real-time | Block suspicious |
| Reversal | Audit only | Post-processing | Log for investigation |

### 4.2 Processing Models

**Synchronous Flows (Real-time):**
- Transfer posting
- Cash withdrawal
- High-value transactions (>IDR 10M)

**Asynchronous Flows (Near real-time):**
- Balance inquiries
- Transfer inquiries
- Reversals
- Low-value transactions (<IDR 1M)

### 4.3 Integration Points
- **EDC Adapter:** Primary integration point at domain layer
- **Janus:** User profile enrichment for risk scoring
- **Auth Service:** Session validation and user context
- **Accounting:** Post-decision reconciliation
- **Event Bus (Kafka):** Async updates and audit events

---

## 5. High-Level Architecture

### 5.1 System Architecture Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        MA[Mobile App<br/>BukuWarung]
        POS[POS Terminal<br/>EDC Device]
        WEB[Web Dashboard]
        AGENT[BukuAgen App]
    end

    subgraph "API Gateway"
        APIGW[API Gateway<br/>Rate Limiting<br/>Auth Token Validation]
    end

    subgraph "BukuWarung Core Services"
        subgraph "Transaction Processing"
            EDC[EDC Adapter Service<br/>Hexagonal Architecture<br/>Port: 8080]
            EDCDOMAIN[EDC Domain Layer<br/>Business Logic]
            EDCPORTS[EDC Ports<br/>Flagright Integration]
        end

        subgraph "Identity & Auth"
            AUTH[Multi-Auth Service<br/>JWT/Session Mgmt<br/>Port: 9020]
            JANUS[Janus KYC Service<br/>Identity Verification<br/>Port: 9030]
        end

        subgraph "Financial Services"
            ACCOUNTING[Accounting Service<br/>Ledger Management]
            PAYMENT[Payment Service<br/>Settlement]
            BANKING[Banking Service<br/>Account Management]
        end
    end

    subgraph "Integration Layer"
        FLAGRIGHT[Flagright Adapter<br/>API Client<br/>Circuit Breaker]
        KAFKA[Kafka Event Bus<br/>Transaction Events<br/>Audit Trail]
        REDIS[Redis Cache<br/>User Status<br/>Allow Lists]
    end

    subgraph "External Systems"
        subgraph "Flagright Platform"
            FRAPI[Flagright API<br/>api.flagright.com]
            FRWH[Flagright Webhooks]
            FRDASH[Flagright Dashboard<br/>Risk Operations]
        end

        subgraph "Banking Switchers"
            AJ[AJ Switcher<br/>ISO 8583]
            NOBU[NOBU Switcher]
            RINTIS[RINTIS Switcher]
        end
    end

    %% Client connections
    MA --> APIGW
    POS --> APIGW
    WEB --> APIGW
    AGENT --> APIGW

    %% API Gateway routing
    APIGW --> EDC
    APIGW --> AUTH

    %% EDC internal flow
    EDC --> EDCDOMAIN
    EDCDOMAIN --> EDCPORTS
    
    %% Service interactions
    EDC --> AUTH
    EDC --> JANUS
    EDCPORTS --> FLAGRIGHT
    FLAGRIGHT --> FRAPI
    
    %% Event flows
    EDC --> KAFKA
    KAFKA --> ACCOUNTING
    KAFKA --> PAYMENT
    
    %% Cache interactions
    EDC --> REDIS
    AUTH --> REDIS
    
    %% Banking connections
    EDC --> AJ
    EDC --> NOBU
    EDC --> RINTIS
    
    %% Webhook flow
    FRWH --> APIGW
    APIGW --> EDC
    
    %% Dashboard access
    FRDASH -.->|Manual Review| WEB

    style FLAGRIGHT fill:#f9f,stroke:#333,stroke-width:2px
    style FRAPI fill:#f9f,stroke:#333,stroke-width:2px
    style EDC fill:#bbf,stroke:#333,stroke-width:2px
```

### 5.2 Integration Architecture Across BukuWarung Services

#### 5.2.1 Service Integration Matrix

| Service | Integration Type | Flagright Touchpoints | Data Flow | Timing |
|---------|-----------------|----------------------|-----------|--------|
| **EDC Adapter** | Primary | Transaction Verify API | Real-time screening | Synchronous |
| **Multi-Auth** | Secondary | User Create/Update API | User lifecycle | Async batch |
| **Janus** | Data Provider | Via EDC Adapter | KYC enrichment | Pre-transaction |
| **Accounting** | Event Consumer | Via Kafka | Reconciliation | Post-transaction |
| **Payment Service** | Event Producer | Via EDC Adapter | Settlement status | Async |
| **Banking Service** | Event Producer | Via EDC Adapter | Account events | Async |

#### 5.2.2 Detailed Service Interactions

**A. EDC Adapter Integration (Primary)**
```
Transaction Flow:
1. Receive ISO 8583 message from POS/ATM
2. Authenticate via Multi-Auth Service
3. Fetch KYC data from Janus
4. Build Flagright payload
5. Call Flagright Verify API
6. Process decision (ALLOW/FLAG/BLOCK)
7. Route to appropriate switcher
8. Publish events to Kafka
```

**B. Multi-Auth Service Integration**
```
User Lifecycle:
1. User registration → Create user in Flagright
2. User profile update → Update Flagright user
3. User ban/block → Update user status in Flagright
4. Device change → Send device context to Flagright
5. Session validation → Cache Flagright user status
```

**C. Janus KYC Service Integration**
```
KYC Data Flow:
1. Store KYC verification results
2. Provide KYC tier to EDC Adapter
3. Enrich transaction with:
   - Liveness check status (VIDA/IDFy)
   - Document verification status
   - Risk tier classification
   - Business verification (KYB)
```

### 5.3 Data Flow Architecture

```mermaid
sequenceDiagram
    participant Client as Mobile/POS Client
    participant Gateway as API Gateway
    participant EDC as EDC Adapter
    participant Auth as Multi-Auth
    participant Janus as Janus KYC
    participant FR as Flagright API
    participant Switcher as Bank Switcher
    participant Kafka as Event Bus
    participant Accounting as Accounting

    %% Transaction initiation
    Client->>Gateway: POST /transfer
    Gateway->>Auth: Validate session
    Auth-->>Gateway: Session valid
    Gateway->>EDC: Process transaction
    
    %% Pre-transaction enrichment
    EDC->>Auth: Get user context
    Auth-->>EDC: User details + device info
    EDC->>Janus: Get KYC data
    Janus-->>EDC: KYC tier + verification status
    
    %% Flagright screening
    EDC->>EDC: Build Flagright request
    EDC->>FR: POST /transactions/verify
    Note over FR: Risk scoring<br/>Rule evaluation<br/>ML models
    FR-->>EDC: Decision: ALLOW/FLAG/BLOCK
    
    %% Decision handling
    alt ALLOW or FLAG
        EDC->>Switcher: Process transaction
        Switcher-->>EDC: Success/Failure
        EDC->>Kafka: Publish transaction event
        EDC-->>Client: Transaction response
        
        %% Async processing
        Kafka-->>Accounting: Update ledger
        
        %% Transaction lifecycle
        EDC->>FR: POST /transaction-events
        Note over FR: Update transaction state
    else BLOCK
        EDC-->>Client: Transaction declined
        EDC->>Kafka: Publish blocked event
    end
    
    %% Webhook handling (async)
    FR->>Gateway: Webhook: Case created
    Gateway->>EDC: Process webhook
    EDC->>Kafka: Publish alert event
```

### 5.4 Component Responsibilities

#### 5.4.1 EDC Adapter Service (Hexagonal Architecture)

**Domain Layer:**
- Transaction business logic
- Risk decision enforcement
- Velocity limit checking
- Transaction state management

**Application Layer:**
- Use case orchestration
- Service coordination
- Transaction workflow

**Infrastructure Layer:**
- **Flagright Adapter:**
  - API client implementation
  - Request/response mapping
  - Circuit breaker logic
  - Timeout handling
- **Persistence Adapter:**
  - Transaction storage
  - Audit log persistence
- **Event Publisher:**
  - Kafka event publishing
  - Event serialization

**Port Interfaces:**
```java
// Outbound port for Flagright
public interface FlagrightPort {
    TransactionDecision verifyTransaction(Transaction tx);
    void sendTransactionEvent(TransactionEvent event);
    UserStatus checkUserStatus(String userId);
}

// Inbound port for webhook handling
public interface WebhookPort {
    void handleFlagrightWebhook(WebhookPayload payload);
}
```

#### 5.4.2 Multi-Auth Service Integration

**User Management Flow:**
```
1. User Registration:
   - Create user in local DB
   - Send user to Flagright (async)
   - Store Flagright user ID

2. User Updates:
   - Critical fields (phone, address): Real-time
   - Non-critical fields: Batch every 15 minutes
   - Update cache on change

3. User Status:
   - Check Flagright status on login
   - Cache for 5 minutes
   - Invalidate on user events
```

#### 5.4.3 Janus KYC Service Integration

**KYC Data Enrichment:**
```json
{
  "userId": "usr_12345",
  "kycTier": "GOLD",
  "verificationStatus": {
    "identityVerified": true,
    "livenessCheck": "PASSED",
    "documentVerified": true,
    "provider": "VIDA"
  },
  "riskProfile": {
    "tier": "LOW",
    "score": 85,
    "lastUpdated": "2025-12-22T10:00:00Z"
  },
  "businessVerification": {
    "status": "VERIFIED",
    "businessType": "MERCHANT",
    "category": "RETAIL"
  }
}
```

### 5.5 Failure & Resilience Patterns

#### 5.5.1 Circuit Breaker Implementation

```
States & Transitions:
┌──────────┐  Success Rate >80%  ┌──────────────┐
│  CLOSED  │ ◀─────────────────  │  HALF_OPEN   │
│ (Normal) │                      │ (Testing)    │
└────┬─────┘                      └──────▲───────┘
     │                                    │
     │ Error Rate >50%                    │ Timer expires
     │ (10 sec window)                    │ (60 seconds)
     ▼                                    │
┌──────────┐                              │
│   OPEN   │ ─────────────────────────────┘
│ (Bypass) │
└──────────┘
```

#### 5.5.2 Fallback Strategy Matrix

| Scenario | Detection | Primary Action | Fallback | Recovery |
|----------|-----------|---------------|----------|----------|
| Flagright timeout | >300ms | Use cached decision | Allow-list check | Async retry |
| Circuit open | CB state | Skip Flagright | Local rules | Auto-recovery |
| Network error | Exception | Retry once | Fail-open/closed | Alert ops |
| Invalid response | Validation | Log error | Block transaction | Manual review |
| Rate limit | 429 status | Exponential backoff | Queue for batch | Auto-retry |

---

## 6. Detailed Flow Design

### 6.1 Transfer Posting Flow (EDC Adapter)

```mermaid
sequenceDiagram
    participant POS as POS/ATM
    participant EDC as EDC Adapter
    participant Auth as Multi-Auth
    participant Janus as Janus
    participant Cache as Redis
    participant FR as Flagright
    participant Switch as Switcher
    participant Kafka as Kafka

    %% Transaction initiation
    POS->>EDC: ISO 8583 Transfer Request
    EDC->>EDC: Parse ISO message
    
    %% Authentication
    EDC->>Auth: Validate merchant/PIN
    Auth->>Cache: Check session
    Cache-->>Auth: Session data
    Auth-->>EDC: Auth success + User ID
    
    %% KYC enrichment
    EDC->>Janus: GET /users/{id}/kyc
    Janus-->>EDC: KYC tier, verification status
    
    %% Local checks
    EDC->>Cache: Check velocity limits
    Cache-->>EDC: Current velocity
    
    %% Flagright screening
    EDC->>EDC: Build Flagright payload
    EDC->>FR: POST /transactions/verify
    Note over FR: ML scoring<br/>Rule engine<br/>Sanctions check
    
    alt Success Response
        FR-->>EDC: {decision: "ALLOW"}
        EDC->>Switch: Forward transaction
        Switch-->>EDC: Success response
        EDC->>Kafka: Publish success event
        EDC->>FR: POST /transaction-events<br/>{status: "SUCCESSFUL"}
        EDC-->>POS: ISO 8583 Response (00)
    else Flagged Response
        FR-->>EDC: {decision: "FLAG"}
        EDC->>EDC: Mark for review
        EDC->>Switch: Forward transaction
        Switch-->>EDC: Success response
        EDC->>Kafka: Publish flagged event
        EDC-->>POS: ISO 8583 Response (00)
    else Blocked Response
        FR-->>EDC: {decision: "BLOCK"}
        EDC->>Kafka: Publish blocked event
        EDC-->>POS: ISO 8583 Response (51)
    else Timeout >300ms
        EDC->>Cache: Check allow-list
        Cache-->>EDC: User status
        EDC->>EDC: Apply fallback rules
        EDC->>Switch: Forward if allowed
        EDC->>Kafka: Publish timeout event
        EDC-->>POS: ISO 8583 Response
    end
```

**ISO 8583 Response Mapping:**

| Flagright Decision | ISO Response Code | Action Taken |
|-------------------|------------------|--------------|
| ALLOW | 00 (Approved) | Process normally |
| FLAG | 00 (Approved) | Process with audit flag |
| BLOCK | 51 (Insufficient funds) | Mask as generic decline |
| ERROR | 96 (System error) | Temporary failure |

### 6.2 Balance Inquiry Flow

```mermaid
sequenceDiagram
    participant POS as POS/ATM
    participant EDC as EDC Adapter
    participant Auth as Multi-Auth
    participant Cache as Redis
    participant FR as Flagright
    participant Switch as Switcher

    POS->>EDC: ISO 8583 Balance Inquiry
    EDC->>Auth: Validate credentials
    Auth-->>EDC: User ID
    
    EDC->>Cache: Check user status cache
    alt Cache Hit
        Cache-->>EDC: User status (cached)
    else Cache Miss
        EDC->>FR: GET /users/{id}/status
        FR-->>EDC: User status
        EDC->>Cache: Store status (5 min TTL)
    end
    
    alt User OK
        EDC->>Switch: Forward inquiry
        Switch-->>EDC: Balance response
        EDC-->>POS: ISO 8583 Response (00)
    else User Blocked
        EDC-->>POS: ISO 8583 Response (51)
    end
```

### 6.3 Cash Withdrawal Flow

```mermaid
sequenceDiagram
    participant ATM as ATM
    participant EDC as EDC Adapter
    participant Auth as Multi-Auth
    participant Janus as Janus
    participant FR as Flagright
    participant Switch as Switcher
    participant Kafka as Kafka

    ATM->>EDC: ISO 8583 Withdrawal Request
    EDC->>Auth: Authenticate + Get limits
    Auth-->>EDC: User limits
    
    EDC->>Janus: Get KYC tier
    Janus-->>EDC: KYC data
    
    EDC->>FR: POST /transactions/verify<br/>{type: "WITHDRAWAL"}
    FR-->>EDC: Decision
    
    alt ALLOW
        EDC->>Switch: Process withdrawal
        Switch-->>EDC: Success
        EDC->>FR: POST /transaction-events<br/>{status: "SUCCESSFUL"}
        EDC-->>ATM: Dispense cash (00)
    else BLOCK
        EDC->>Kafka: Publish fraud alert
        EDC-->>ATM: Decline (51)
    end
```

### 6.4 EDC Adapter Implementation (Hexagonal Architecture)

#### 6.4.1 Domain Layer Implementation

```java
// Domain Model
@Entity
public class Transaction {
    @Id
    private String transactionId;
    private TransactionType type;
    private Money amount;
    private String originUserId;
    private String destinationUserId;
    private PaymentMethod paymentMethod;
    private FraudDecision fraudDecision;
    private TransactionStatus status;
    private Instant createdAt;
    
    public boolean requiresFraudCheck() {
        return type != TransactionType.BALANCE_INQUIRY &&
               amount.isGreaterThan(Money.of(0, "IDR"));
    }
}

// Domain Service
@DomainService
public class FraudScreeningService {
    private final FlagrightPort flagrightPort;
    private final UserRepository userRepository;
    
    public FraudDecision screenTransaction(Transaction transaction) {
        if (!transaction.requiresFraudCheck()) {
            return FraudDecision.allow();
        }
        
        User user = userRepository.findById(transaction.getOriginUserId());
        TransactionContext context = buildContext(transaction, user);
        
        return flagrightPort.verifyTransaction(context);
    }
}
```

#### 6.4.2 Application Layer (Use Cases)

```java
@UseCase
public class ProcessTransferUseCase {
    private final TransactionRepository repository;
    private final FraudScreeningService fraudService;
    private final SwitcherPort switcherPort;
    private final EventPublisher eventPublisher;
    private final FlagrightPort flagrightPort;
    
    @Transactional
    public TransferResult execute(TransferCommand command) {
        // 1. Create transaction
        Transaction tx = Transaction.fromCommand(command);
        repository.save(tx);
        
        // 2. Fraud screening
        FraudDecision decision = fraudService.screenTransaction(tx);
        tx.setFraudDecision(decision);
        
        // 3. Handle decision
        if (decision.isBlocked()) {
            tx.setStatus(TransactionStatus.BLOCKED);
            repository.save(tx);
            eventPublisher.publish(new TransactionBlockedEvent(tx));
            return TransferResult.blocked(decision.getReason());
        }
        
        // 4. Process with switcher
        try {
            SwitcherResponse response = switcherPort.processTransfer(tx);
            tx.setStatus(response.isSuccess() ? 
                TransactionStatus.COMPLETED : TransactionStatus.FAILED);
            
            // 5. Update Flagright
            flagrightPort.sendTransactionEvent(
                TransactionEvent.of(tx.getTransactionId(), tx.getStatus())
            );
            
            // 6. Publish events
            if (decision.isFlagged()) {
                eventPublisher.publish(new TransactionFlaggedEvent(tx));
            }
            
            repository.save(tx);
            return TransferResult.success();
            
        } catch (SwitcherException e) {
            tx.setStatus(TransactionStatus.FAILED);
            repository.save(tx);
            return TransferResult.failed(e.getMessage());
        }
    }
}
```

#### 6.4.3 Infrastructure Layer (Adapters)

```java
@Component
public class FlagrightAdapter implements FlagrightPort {
    private final FlagrightApiClient client;
    private final CircuitBreaker circuitBreaker;
    private final RedisTemplate<String, Object> redis;
    private final MeterRegistry metrics;
    
    @Override
    public FraudDecision verifyTransaction(TransactionContext context) {
        return circuitBreaker.executeSupplier(() -> {
            Timer.Sample sample = Timer.start(metrics);
            try {
                VerifyRequest request = mapToRequest(context);
                
                CompletableFuture<VerifyResponse> future = client
                    .verifyTransaction(request)
                    .orTimeout(300, TimeUnit.MILLISECONDS);
                
                VerifyResponse response = future.join();
                
                sample.stop(metrics.timer("flagright.verify.success"));
                return mapToDecision(response);
                
            } catch (TimeoutException e) {
                sample.stop(metrics.timer("flagright.verify.timeout"));
                return fallbackDecision(context);
            } catch (Exception e) {
                sample.stop(metrics.timer("flagright.verify.error"));
                throw new FlagrightException("Verification failed", e);
            }
        });
    }
    
    private FraudDecision fallbackDecision(TransactionContext context) {
        // Check allow-list
        String key = "allowlist:" + context.getUserId();
        Boolean allowed = redis.opsForValue().get(key);
        
        if (Boolean.TRUE.equals(allowed)) {
            return FraudDecision.allowWithFlag("TIMEOUT_ALLOWLIST");
        }
        
        // Check velocity
        if (checkLocalVelocity(context)) {
            return FraudDecision.block("VELOCITY_EXCEEDED");
        }
        
        // Default based on amount
        if (context.getAmount().isLessThan(Money.of(1000000, "IDR"))) {
            return FraudDecision.allowWithFlag("TIMEOUT_LOWVALUE");
        }
        
        return FraudDecision.block("TIMEOUT_HIGHVALUE");
    }
    
    private VerifyRequest mapToRequest(TransactionContext context) {
        return VerifyRequest.builder()
            .transactionId(context.getTransactionId())
            .userId(context.getUserId())
            .amount(AmountDto.of(
                context.getAmount().getValue(),
                context.getAmount().getCurrency()
            ))
            .type(mapTransactionType(context.getType()))
            .paymentMethod(context.getPaymentMethod())
            .originUserId(context.getOriginUserId())
            .destinationUserId(context.getDestinationUserId())
            .deviceContext(mapDeviceContext(context))
            .metadata(buildMetadata(context))
            .build();
    }
}
```

### 6.5 Multi-Service Integration Patterns

#### 6.5.1 User Creation Flow (Multi-Auth → Flagright)

```java
@Service
public class UserSyncService {
    private final FlagrightClient flagright;
    private final JanusClient janus;
    private final KafkaTemplate<String, Object> kafka;
    
    @EventListener
    public void handleUserCreated(UserCreatedEvent event) {
        // Fetch KYC data
        KycData kyc = janus.getKycData(event.getUserId());
        
        // Create Flagright user
        CreateUserRequest request = CreateUserRequest.builder()
            .userId(event.getUserId())
            .legalName(kyc.getLegalName())
            .dateOfBirth(kyc.getDateOfBirth())
            .nationalId(kyc.getNationalId())
            .phone(event.getPhoneNumber())
            .address(kyc.getAddress())
            .kycStatus(mapKycStatus(kyc))
            .userType("BUSINESS") // BukuAgen/BukuPay
            .build();
        
        try {
            FlagrightUser user = flagright.createUser(request);
            kafka.send("user.synced", new UserSyncedEvent(user.getId()));
        } catch (Exception e) {
            kafka.send("user.sync.failed", new SyncFailedEvent(event.getUserId()));
        }
    }
}
```

#### 6.5.2 KYC Update Flow (Janus → Flagright)

```java
@Component
public class KycUpdateHandler {
    private final FlagrightClient flagright;
    private final UserRepository userRepo;
    
    @KafkaListener(topics = "kyc.verified")
    public void handleKycVerified(KycVerifiedEvent event) {
        User user = userRepo.findById(event.getUserId());
        
        UpdateUserRequest update = UpdateUserRequest.builder()
            .kycTier(event.getTier())
            .verificationStatus("VERIFIED")
            .livenessCheck(event.getLivenessStatus())
            .documentVerified(true)
            .riskScore(calculateRiskScore(event))
            .build();
        
        flagright.updateUser(user.getFlagrightId(), update);
    }
}
```

---

## 7. API Contract & Data Mapping

### 7.1 Flagright Endpoints

| Operation | Endpoint | Method | Purpose |
|-----------|----------|--------|---------|
| Verify Transaction | `/transactions/verify` | POST | Real-time screening |
| Get Transaction | `/transactions/{id}` | GET | Status check |
| Create Event | `/transaction-events` | POST | Update lifecycle |
| Create User | `/users/consumer` | POST | User onboarding |
| Batch Verify | `/batch/transactions/verify` | POST | Bulk processing |

### 7.2 Request Mapping

**EDC Domain → Flagright Model:**

```json
{
  "transactionId": "edc_{uuid}",
  "type": "TRANSFER",
  "timestamp": "ISO-8601",
  "userId": "{janus_user_id}",
  "amount": {
    "value": 1000000,
    "currency": "IDR"
  },
  "paymentMethod": "BANK_ACCOUNT",
  "originUserId": "{sender_id}",
  "destinationUserId": "{receiver_id}",
  "metadata": {
    "edcTerminalId": "xxx",
    "switcherCode": "AJ",
    "merchantId": "xxx"
  }
}
```

### 7.3 Idempotency Strategy
- Use EDC transaction UUID as idempotency key
- Implement request deduplication at API gateway
- Store responses in Redis with 24hr TTL
- Correlation ID format: `edc_{service}_{timestamp}_{uuid}`

---

## 8. Webhooks & Event Handling

### 8.1 Webhook Security
- **HMAC-SHA256** signature verification on all webhooks
- **IP Allowlisting** for Flagright servers
- **TLS 1.3** minimum for webhook endpoints
- **Request replay protection** with timestamp validation

### 8.2 Event Types & Processing

| Event Type | Processing | SLA | Action |
|------------|-----------|-----|---------|
| `case.created` | Async | 5min | Create support ticket |
| `case.updated` | Async | 5min | Update transaction status |
| `rule.triggered` | Real-time | 30sec | Alert operations team |
| `transaction.blocked` | Real-time | 30sec | Notify merchant |

### 8.3 Retry & DLQ Strategy
```
Retry Policy:
- Attempts: 3
- Backoff: Exponential (1s, 5s, 30s)
- Max delay: 5 minutes
- DLQ after: 3 failures

DLQ Processing:
- Manual review queue
- Daily reconciliation job
- Alert on >100 messages
```

### 8.4 State Reconciliation
- **Hourly sync** of transaction states
- **Daily reconciliation** report
- **Mismatch handling** via compensating transactions
- **Audit log** retention for 7 years

---

## 9. Security & Compliance

### 9.1 Authentication & Authorization
- **API Key Management:**
  - Separate keys for sandbox/production
  - Rotation every 90 days
  - Vault-based storage (HashiCorp Vault)
  
- **HMAC Signatures:**
  - SHA-256 for webhook verification
  - Request signing for sensitive operations

### 9.2 PII Handling
- **Data Masking:** PAN, phone numbers in logs
- **Encryption:** TLS 1.3 in transit, AES-256 at rest
- **Tokenization:** Sensitive fields replaced with tokens
- **Access Control:** Role-based with audit trail

### 9.3 Data Retention
- **Transaction data:** 7 years (regulatory requirement)
- **Audit logs:** 7 years
- **Temporary cache:** 24 hours
- **PII purge:** Per user request (GDPR)

### 9.4 Regulatory Alignment
- **Bank Indonesia:** Real-time monitoring compliance
- **OJK Requirements:** Transaction reporting
- **AML/CFT:** Sanctions screening, PEP checks
- **Data Localization:** All data stored in Indonesia

---

## 10. Performance & Scalability

### 10.1 Latency Budget

| Component | Budget | Measurement Point |
|-----------|--------|-------------------|
| EDC → Flagright | 100ms | API call |
| Flagright Processing | 150ms | Internal SLA |
| Response Handling | 50ms | Decision processing |
| **Total Added Latency** | **300ms** | End-to-end |

### 10.2 Capacity Planning
- **Expected TPS:** 500 baseline, 2000 peak
- **Flagright API Limits:** 10,000 TPS
- **Connection Pool:** 100 connections
- **Timeout Settings:** 300ms hard timeout
- **Circuit Breaker:** Open at 50% error rate over 10 seconds

### 10.3 Performance Optimizations
- **Response Caching:** 5-minute TTL for user status
- **Batch Processing:** Low-priority transactions
- **Connection Pooling:** Persistent HTTPS connections
- **Async Webhooks:** Non-blocking event processing

---

## 11. Failure Scenarios & Mitigations

### 11.1 Scenario Analysis

| Failure Mode | Detection | Mitigation | Recovery |
|--------------|-----------|------------|----------|
| Flagright API Down | Health check failure | Allow-list mode | Auto-retry after 60s |
| Partial Timeout | >300ms response | Process with flag | Async reconciliation |
| Webhook Delay | Queue depth >1000 | Scale workers | Process in priority order |
| Data Inconsistency | Daily reconciliation | Compensating transaction | Manual review |
| Certificate Expiry | 30-day warning | Auto-renewal | Rollback to previous |

### 11.2 Circuit Breaker Configuration
```
States:
- Closed: Normal operation
- Open: Skip Flagright, use fallback
- Half-Open: Test with 10% traffic

Thresholds:
- Error rate: 50% over 10 seconds → Open
- Success rate: 80% over 30 seconds → Closed
- Timeout: 300ms per request
```

### 11.3 Fallback Strategy
1. **Allow-list Mode:** Pre-approved merchants/users only
2. **Velocity Checks:** Local rules for obvious fraud
3. **Async Screening:** Queue for later processing
4. **Manual Review:** High-value transactions held

---

## 12. Observability & Monitoring

### 12.1 Logging Standards

**Structured Logs (JSON):**
```json
{
  "timestamp": "ISO-8601",
  "service": "edc-adapter",
  "correlation_id": "edc_xxx",
  "flagright_decision": "ALLOW",
  "latency_ms": 89,
  "user_id": "masked",
  "amount": 1000000
}
```

### 12.2 Key Metrics

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| `flagright.latency.p99` | <300ms | >500ms |
| `flagright.error.rate` | <0.1% | >1% |
| `transaction.blocked.rate` | <5% | >10% |
| `circuit.breaker.open` | 0 | >0 |
| `webhook.queue.depth` | <100 | >1000 |

### 12.3 Dashboards
- **Operations Dashboard:** Real-time metrics, error rates
- **Fraud Dashboard:** Block/flag rates, rule triggers
- **Compliance Dashboard:** AML alerts, case status
- **Performance Dashboard:** Latency, throughput

### 12.4 Alerting

**P1 Alerts (Immediate):**
- Circuit breaker open
- API error rate >5%
- Webhook processing stopped

**P2 Alerts (15 minutes):**
- Latency degradation
- Queue buildup
- Certificate expiration warning

---

## 13. Rollout & Migration Plan

### 13.1 Environment Progression
```
Sandbox (Week 1-2):
- Integration development
- API contract validation
- Load testing

Staging (Week 3-4):
- End-to-end testing
- Performance validation
- Security assessment

Production (Week 5-8):
- Gradual rollout
- Monitor and tune
```

### 13.2 Feature Flag Strategy

**Phase 1: Shadow Mode (Week 5)**
- 100% traffic shadowed
- No enforcement
- Collect metrics

**Phase 2: Pilot Merchants (Week 6)**
- 1% enforcement
- Selected low-risk merchants
- Monitor false positives

**Phase 3: Gradual Rollout (Week 7-8)**
- 10% → 25% → 50% → 100%
- Daily progression
- Rollback capability

### 13.3 Rollback Plan
1. **Feature Flag:** Disable enforcement immediately
2. **Circuit Breaker:** Auto-fallback to allow-list
3. **DNS Failover:** Route to previous version
4. **Data Recovery:** Replay from event store

### 13.4 Success Criteria
- Fraud rate reduction >30%
- False positive rate <2%
- Latency impact <100ms P99
- Zero critical incidents
- Operational team trained

---

## 14. Open Questions & Risks

### 14.1 Business Decisions Pending
1. **Risk Appetite:** Acceptable false positive rate?
2. **Merchant Communication:** How to notify about blocks?
3. **Override Process:** Who can override automated decisions?
4. **Pricing Model:** Transaction-based or subscription?

### 14.2 Technical Unknowns
1. **Flagright Latency:** Actual P99 in production?
2. **Data Quality:** Janus KYC completeness impact?
3. **Peak Load:** Chinese New Year surge handling?
4. **Integration Complexity:** Custom rules migration effort?

### 14.3 Risk Register

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Latency SLA breach | Medium | High | Cache, async processing |
| False positive spike | Low | High | Gradual rollout, tuning |
| Data breach | Low | Critical | Encryption, access control |
| Regulatory non-compliance | Low | High | Compliance review |
| Vendor lock-in | Medium | Medium | Abstract interface design |

---

## 15. Appendix

### 15.1 Glossary

| Term | Definition |
|------|------------|
| **EDC** | Electronic Data Capture - POS/ATM transaction processing |
| **Switcher** | Banking network gateway (AJ, NOBU, RINTIS) |
| **ISO 8583** | Financial transaction card messaging standard |
| **PEP** | Politically Exposed Person |
| **AML/CFT** | Anti-Money Laundering / Counter Financing of Terrorism |
| **KYC/KYB** | Know Your Customer / Know Your Business |
| **TPS** | Transactions Per Second |
| **DLQ** | Dead Letter Queue |

### 15.2 Reference Documentation
- [Flagright API Documentation](https://docs.flagright.com)
- [EDC Adapter Architecture](/EDC-Adapter-Architecture.md)
- [Janus Architecture](/JANUS-ARCHITECTURE.md)
- [Multi-Auth Architecture](/MULTI_AUTH_ARCHITECTURE.md)
- [ISO 8583 Specification](https://www.iso.org/standard/31628.html)
- [Bank Indonesia Regulations](https://www.bi.go.id)

### 15.3 Sample Payloads

**Transaction Verify Request:**
```json
{
  "transactionId": "edc_20251222_abc123",
  "type": "TRANSFER",
  "timestamp": "2025-12-22T10:30:00Z",
  "userId": "usr_merchant_12345",
  "amount": {
    "value": 5000000,
    "currency": "IDR"
  },
  "paymentMethod": "BANK_ACCOUNT",
  "originPaymentDetails": {
    "type": "BANK_ACCOUNT",
    "bankAccount": {
      "accountNumber": "****1234",
      "bankCode": "014"
    }
  },
  "destinationPaymentDetails": {
    "type": "BANK_ACCOUNT",
    "bankAccount": {
      "accountNumber": "****5678",
      "bankCode": "002"
    }
  },
  "metadata": {
    "edcTerminalId": "TRM001",
    "merchantId": "MRC12345",
    "sessionId": "sess_abc123"
  }
}
```

**Transaction Verify Response:**
```json
{
  "transactionId": "edc_20251222_abc123",
  "status": "SUCCESSFUL",
  "riskScore": 0.12,
  "decision": "ALLOW",
  "reasons": [],
  "rulesTriggered": [
    {
      "ruleId": "rule_velocity_check",
      "ruleName": "Daily Velocity Limit",
      "ruleDescription": "Check daily transaction limits",
      "score": 0.1
    }
  ],
  "createdAt": "2025-12-22T10:30:00.150Z"
}
```

### 15.4 Contact Information

**Architecture Team:**
- Email: architecture@bukuwarung.com
- Slack: #arch-review-board

**Integration Support:**
- Flagright: support@flagright.com
- Internal: platform-team@bukuwarung.com

---

*End of RFC Document*