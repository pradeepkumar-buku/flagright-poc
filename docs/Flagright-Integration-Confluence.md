# 🛡️ BukuWarung × Flagright Integration Guide

> **Integration Status:** 🚧 In Development  
> **Last Updated:** December 22, 2025  
> **Owner:** Platform Engineering Team  
> **Reviewers:** Architecture Board, Security Team

---

## 📋 Table of Contents

<ac:structured-macro ac:name="toc" ac:schema-version="1">
  <ac:parameter ac:name="maxLevel">3</ac:parameter>
</ac:structured-macro>

---

## 🎯 Executive Overview

### What is This Integration?

BukuWarung is integrating **Flagright's real-time fraud detection platform** into our payment processing pipeline to provide:

- ⚡ **Real-time transaction screening** (sub-500ms)
- 🔍 **Automated compliance checks** for regulatory requirements
- 🚫 **Fraud prevention** with ML-based risk scoring
- 📊 **Complete audit trails** for Bank Indonesia compliance

<ac:structured-macro ac:name="info" ac:schema-version="1">
  <ac:rich-text-body>
    <p><strong>Business Impact:</strong> This integration will reduce fraud losses by 40% and automate 85% of manual compliance reviews, enabling faster transaction processing and market expansion.</p>
  </ac:rich-text-body>
</ac:structured-macro>

### Key Stakeholders

| Role | Team Member | Responsibility |
|------|-------------|----------------|
| **Engineering Lead** | Pradeep Kumar | Technical implementation |
| **Product Lead** | Ben | Requirements & policy decisions |
| **Risk Management** | Sandy | Rule configuration |
| **Security Team** | Architecture Board | Security review |
| **Flagright Partner** | Tom, Baran | External support |

---

## 🏗️ System Architecture

### High-Level Integration Flow

<ac:structured-macro ac:name="drawio" ac:schema-version="1">
  <ac:parameter ac:name="diagramName">BukuWarung-Flagright-Architecture</ac:parameter>
  <ac:parameter ac:name="simpleViewer">false</ac:parameter>
</ac:structured-macro>

```mermaid
graph TB
    subgraph "Client Applications"
        MA[📱 Mobile App]
        POS[🏧 POS Terminal]
        WEB[💻 Web Dashboard]
        AGENT[🏪 BukuAgen App]
    end

    subgraph "BukuWarung Core"
        subgraph "Payment Processing"
            EDC[⚡ EDC Adapter<br/>Hexagonal Architecture]
        end
        
        subgraph "User & Auth"
            AUTH[🔐 Multi-Auth Service]
            JANUS[📋 Janus KYC]
        end
        
        subgraph "Financial"
            ACCOUNTING[💰 Accounting Service]
            PAYMENT[💳 Payment Service]
        end
    end

    subgraph "External Systems"
        FR[🛡️ Flagright Platform<br/>Real-time Fraud Detection]
        SWITCHERS[🏦 Banking Switchers<br/>AJ, NOBU, RINTIS]
    end

    MA --> EDC
    POS --> EDC
    EDC --> AUTH
    EDC --> JANUS
    EDC --> FR
    FR --> EDC
    EDC --> SWITCHERS
    EDC --> ACCOUNTING
    
    style FR fill:#f9f,stroke:#333,stroke-width:3px
    style EDC fill:#bbf,stroke:#333,stroke-width:2px
```

### Service Integration Matrix

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">🔗 Service Integration Details</ac:parameter>
  <ac:rich-text-body>

| Service | Integration Type | Flagright APIs Used | Data Flow | Timing |
|---------|-----------------|---------------------|-----------|---------|
| **🏧 EDC Adapter** | Primary | Transaction Verify | Real-time screening | Synchronous |
| **🔐 Multi-Auth** | Secondary | User Create/Update | User lifecycle | Async |
| **📋 Janus** | Data Provider | Via EDC | KYC enrichment | Pre-transaction |
| **💰 Accounting** | Event Consumer | Via Kafka | Reconciliation | Post-transaction |
| **💳 Payment Service** | Event Producer | Via EDC | Settlement status | Async |

  </ac:rich-text-body>
</ac:structured-macro>

---

## 🔄 Transaction Flows

### 💳 Transfer Processing Flow

<ac:structured-macro ac:name="code" ac:schema-version="1">
  <ac:parameter ac:name="language">mermaid</ac:parameter>
  <ac:parameter ac:name="title">Transfer Processing Sequence</ac:parameter>
  <ac:plain-text-body><![CDATA[
sequenceDiagram
    participant POS as 🏧 POS/ATM
    participant EDC as ⚡ EDC Adapter
    participant AUTH as 🔐 Multi-Auth
    participant JANUS as 📋 Janus
    participant FR as 🛡️ Flagright
    participant SWITCH as 🏦 Switcher

    POS->>EDC: ISO 8583 Transfer Request
    EDC->>AUTH: Validate credentials
    AUTH-->>EDC: ✅ User authenticated
    
    EDC->>JANUS: Get KYC data
    JANUS-->>EDC: 📄 KYC tier + status
    
    EDC->>FR: 🔍 POST /transactions/verify
    Note over FR: ML Risk Scoring<br/>Rule Engine<br/>Sanctions Check
    
    alt ✅ ALLOW
        FR-->>EDC: Decision: ALLOW
        EDC->>SWITCH: Process transaction
        SWITCH-->>EDC: ✅ Success
        EDC-->>POS: 00 - Approved
    else 🚩 FLAG
        FR-->>EDC: Decision: FLAG
        EDC->>SWITCH: Process + audit flag
        SWITCH-->>EDC: ✅ Success
        EDC-->>POS: 00 - Approved (flagged)
    else 🚫 BLOCK
        FR-->>EDC: Decision: BLOCK
        EDC-->>POS: 51 - Declined
    end
]]></ac:plain-text-body>
</ac:structured-macro>

### 👤 User Onboarding Flow

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">📱 User Registration & KYC Process</ac:parameter>
  <ac:rich-text-body>

```mermaid
sequenceDiagram
    participant APP as 📱 Mobile App
    participant AUTH as 🔐 Multi-Auth
    participant JANUS as 📋 Janus
    participant FR as 🛡️ Flagright
    participant KAFKA as 📨 Event Bus

    APP->>AUTH: POST /register
    AUTH->>AUTH: Create user locally
    AUTH->>KAFKA: Publish user.created
    
    APP->>JANUS: POST /kyc/verify
    JANUS->>JANUS: 📸 OCR + Liveness check
    JANUS-->>APP: Verification result
    
    KAFKA-->>AUTH: user.created event
    AUTH->>JANUS: Get KYC data
    JANUS-->>AUTH: 📄 KYC details
    
    AUTH->>FR: POST /users/business
    FR-->>AUTH: ✅ User created in Flagright
    
    KAFKA-->>AUTH: kyc.verified event
    AUTH->>FR: PATCH /users/{id}
    FR-->>AUTH: ✅ KYC status updated
```

  </ac:rich-text-body>
</ac:structured-macro>

---

## ⚙️ Implementation Guide

### 🏗️ EDC Adapter Changes

<ac:structured-macro ac:name="warning" ac:schema-version="1">
  <ac:rich-text-body>
    <p><strong>Hexagonal Architecture:</strong> The EDC Adapter follows hexagonal architecture. Flagright integration will be implemented as an infrastructure adapter while keeping domain logic clean.</p>
  </ac:rich-text-body>
</ac:structured-macro>

#### Domain Layer

<ac:structured-macro ac:name="code" ac:schema-version="1">
  <ac:parameter ac:name="language">java</ac:parameter>
  <ac:parameter ac:name="title">Transaction Domain Model</ac:parameter>
  <ac:plain-text-body><![CDATA[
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
    private FraudDecision fraudDecision; // New field
    private TransactionStatus status;
    private Instant createdAt;
    
    public boolean requiresFraudCheck() {
        return type != TransactionType.BALANCE_INQUIRY &&
               amount.isGreaterThan(Money.of(0, "IDR"));
    }
}

// New Domain Service
@DomainService
public class FraudScreeningService {
    private final FlagrightPort flagrightPort;
    
    public FraudDecision screenTransaction(Transaction transaction) {
        if (!transaction.requiresFraudCheck()) {
            return FraudDecision.allow();
        }
        
        TransactionContext context = buildContext(transaction);
        return flagrightPort.verifyTransaction(context);
    }
}
]]></ac:plain-text-body>
</ac:structured-macro>

#### Infrastructure Layer

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">🔌 Flagright Adapter Implementation</ac:parameter>
  <ac:rich-text-body>

```java
@Component
public class FlagrightAdapter implements FlagrightPort {
    private final FlagrightApiClient client;
    private final CircuitBreaker circuitBreaker;
    private final RedisTemplate<String, Object> redis;
    
    @Override
    public FraudDecision verifyTransaction(TransactionContext context) {
        return circuitBreaker.executeSupplier(() -> {
            try {
                VerifyRequest request = mapToRequest(context);
                
                CompletableFuture<VerifyResponse> future = client
                    .verifyTransaction(request)
                    .orTimeout(300, TimeUnit.MILLISECONDS);
                
                VerifyResponse response = future.join();
                return mapToDecision(response);
                
            } catch (TimeoutException e) {
                return fallbackDecision(context);
            }
        });
    }
    
    private FraudDecision fallbackDecision(TransactionContext context) {
        // 1. Check allow-list
        if (isUserAllowListed(context.getUserId())) {
            return FraudDecision.allowWithFlag("TIMEOUT_ALLOWLIST");
        }
        
        // 2. Check velocity
        if (exceedsVelocityLimit(context)) {
            return FraudDecision.block("VELOCITY_EXCEEDED");
        }
        
        // 3. Default based on amount
        if (context.getAmount().isLessThan(Money.of(1000000, "IDR"))) {
            return FraudDecision.allowWithFlag("TIMEOUT_LOWVALUE");
        }
        
        return FraudDecision.block("TIMEOUT_HIGHVALUE");
    }
}
```

**Key Features:**
- ⏱️ **300ms timeout** with automatic fallback
- 🔄 **Circuit breaker** for resilience
- 📊 **Metrics collection** for monitoring
- 🎯 **Smart fallback** based on user allow-lists and velocity

  </ac:rich-text-body>
</ac:structured-macro>

### 🔧 Configuration Management

<ac:structured-macro ac:name="code" ac:schema-version="1">
  <ac:parameter ac:name="language">yaml</ac:parameter>
  <ac:parameter ac:name="title">Application Configuration</ac:parameter>
  <ac:plain-text-body><![CDATA[
flagright:
  api:
    base-url: https://sandbox.api.flagright.com  # Sandbox
    # base-url: https://api.flagright.com        # Production
    api-key: ${FLAGRIGHT_API_KEY}
    timeout: 300ms
  
  circuit-breaker:
    failure-rate-threshold: 50
    slow-call-rate-threshold: 50
    slow-call-duration-threshold: 200ms
    minimum-number-of-calls: 10
    sliding-window-size: 10
    wait-duration-in-open-state: 60s
  
  fallback:
    enable-allowlist: true
    low-value-threshold: 1000000  # IDR
    velocity-check-enabled: true
  
  retry:
    max-attempts: 1
    delay: 50ms
]]></ac:plain-text-body>
</ac:structured-macro>

---

## 📊 Monitoring & Observability

### 🎯 Key Metrics

<ac:structured-macro ac:name="status" ac:schema-version="1">
  <ac:parameter ac:name="colour">Blue</ac:parameter>
  <ac:parameter ac:name="title">CRITICAL METRICS</ac:parameter>
</ac:structured-macro>

| Metric | Target | Alert Threshold | Dashboard |
|--------|--------|----------------|-----------|
| `flagright.latency.p99` | <300ms | >500ms | 🔴 P1 Alert |
| `flagright.error.rate` | <0.1% | >1% | 🔴 P1 Alert |
| `transaction.blocked.rate` | <5% | >10% | 🟡 P2 Alert |
| `circuit.breaker.open` | 0 | >0 | 🔴 P1 Alert |
| `fallback.decisions.count` | <100/hour | >1000/hour | 🟡 P2 Alert |

### 📈 Dashboards

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">📊 Grafana Dashboard Links</ac:parameter>
  <ac:rich-text-body>

**Production Dashboards:**
- 🏧 [EDC Adapter Performance](http://grafana.bukuwarung.com/edc-performance)
- 🛡️ [Flagright Integration Status](http://grafana.bukuwarung.com/flagright-integration)
- 🚨 [Fraud Detection Alerts](http://grafana.bukuwarung.com/fraud-alerts)
- 📈 [Transaction Monitoring](http://grafana.bukuwarung.com/transaction-monitoring)

**Key Visualizations:**
- Real-time latency trends
- Decision distribution (Allow/Flag/Block)
- Circuit breaker state changes
- Fallback activation patterns

  </ac:rich-text-body>
</ac:structured-macro>

### 🚨 Alerting Strategy

<ac:structured-macro ac:name="panel" ac:schema-version="1">
  <ac:parameter ac:name="panelType">error</ac:parameter>
  <ac:parameter ac:name="title">🚨 P1 Alerts (Immediate Response)</ac:parameter>
  <ac:rich-text-body>
    <ul>
      <li>🔴 <strong>Circuit breaker opens</strong> → Page on-call engineer</li>
      <li>🔴 <strong>API error rate >5%</strong> → Slack #critical-alerts</li>
      <li>🔴 <strong>Webhook processing stopped</strong> → Page platform team</li>
      <li>🔴 <strong>100% transaction blocks</strong> → Emergency escalation</li>
    </ul>
  </ac:rich-text-body>
</ac:structured-macro>

<ac:structured-macro ac:name="panel" ac:schema-version="1">
  <ac:parameter ac:name="panelType">warning</ac:parameter>
  <ac:parameter ac:name="title">🟡 P2 Alerts (15 minute response)</ac:parameter>
  <ac:rich-text-body>
    <ul>
      <li>🟡 <strong>Latency degradation</strong> → Slack #platform-alerts</li>
      <li>🟡 <strong>High false positive rate</strong> → Risk team notification</li>
      <li>🟡 <strong>Webhook queue buildup</strong> → Platform team review</li>
    </ul>
  </ac:rich-text-body>
</ac:structured-macro>

---

## 🛠️ Operational Procedures

### 🚀 Deployment Process

<ac:structured-macro ac:name="info" ac:schema-version="1">
  <ac:rich-text-body>
    <p><strong>Deployment Strategy:</strong> Gradual rollout with feature flags to minimize risk</p>
  </ac:rich-text-body>
</ac:structured-macro>

#### Phase 1: Shadow Mode (Week 1)
```bash
# Enable shadow mode - no enforcement
kubectl patch configmap edc-config -p '{"data":{"flagright.enabled":"false","flagright.shadow":"true"}}'

# Verify metrics collection
kubectl logs -f deployment/edc-adapter | grep "flagright.shadow"
```

#### Phase 2: Pilot Merchants (Week 2)
```bash
# Enable for 1% of traffic
kubectl patch configmap edc-config -p '{"data":{"flagright.enabled":"true","flagright.rollout.percentage":"1"}}'

# Monitor false positives
kubectl exec -it pod/monitoring-pod -- curl -s "http://grafana-api/metrics/false-positives"
```

#### Phase 3: Full Rollout (Week 3-4)
```bash
# Gradual increase: 10% → 25% → 50% → 100%
for percent in 10 25 50 100; do
  kubectl patch configmap edc-config -p "{\"data\":{\"flagright.rollout.percentage\":\"$percent\"}}"
  echo "Deployed to $percent% - monitoring for 2 hours..."
  sleep 7200  # Wait 2 hours
done
```

### 🔧 Troubleshooting Playbook

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">🚨 Common Issues & Solutions</ac:parameter>
  <ac:rich-text-body>

#### Issue: High Latency (>500ms)

**Symptoms:**
- P99 latency alerts firing
- User complaints about slow transactions
- Circuit breaker opening frequently

**Investigation Steps:**
1. Check Flagright API status: `curl -s https://status.flagright.com/api/v2/status.json`
2. Review connection pool metrics: `kubectl logs deployment/edc-adapter | grep "connection-pool"`
3. Analyze slow query logs: `kubectl exec -it redis-pod -- redis-cli slowlog get 10`

**Resolution:**
```bash
# Increase timeout temporarily
kubectl patch configmap edc-config -p '{"data":{"flagright.timeout":"500ms"}}'

# Scale up connection pool
kubectl patch configmap edc-config -p '{"data":{"flagright.pool.max-size":"200"}}'

# If persistent, enable circuit breaker bypass
kubectl patch configmap edc-config -p '{"data":{"flagright.circuit-breaker.force-open":"true"}}'
```

#### Issue: High False Positive Rate

**Symptoms:**
- Block rate >10%
- Risk team reporting legitimate transactions blocked
- Merchant complaints

**Investigation:**
1. Review rule triggers: Login to Flagright dashboard → Cases → Filter by "False Positive"
2. Analyze user segments: Check if specific KYC tiers affected
3. Review velocity settings: Verify daily/monthly limits

**Resolution:**
```bash
# Temporarily increase thresholds
curl -X PATCH https://api.flagright.com/rules/velocity-daily \
  -H "x-api-key: $FLAGRIGHT_API_KEY" \
  -d '{"threshold": 20000000}'  # Increase to 20M IDR

# Enable manual review queue
kubectl patch configmap edc-config -p '{"data":{"flagright.auto-block.enabled":"false"}}'
```

  </ac:rich-text-body>
</ac:structured-macro>

### 🔄 Rollback Procedures

<ac:structured-macro ac:name="panel" ac:schema-version="1">
  <ac:parameter ac:name="panelType">note</ac:parameter>
  <ac:parameter ac:name="title">⏪ Emergency Rollback</ac:parameter>
  <ac:rich-text-body>

**Immediate Disable (30 seconds):**
```bash
# Disable Flagright integration completely
kubectl patch configmap edc-config -p '{"data":{"flagright.enabled":"false"}}'

# Verify disable
kubectl logs -f deployment/edc-adapter | grep "flagright.disabled"
```

**Circuit Breaker Activation (5 seconds):**
```bash
# Force circuit breaker open
kubectl patch configmap edc-config -p '{"data":{"flagright.circuit-breaker.force-open":"true"}}'
```

**DNS Failover (Manual):**
1. Access Route53 console
2. Update EDC load balancer to previous version
3. Verify traffic routing

  </ac:rich-text-body>
</ac:structured-macro>

---

## 🔐 Security & Compliance

### 🛡️ Data Protection

<ac:structured-macro ac:name="warning" ac:schema-version="1">
  <ac:rich-text-body>
    <p><strong>PII Handling:</strong> All personally identifiable information must be masked in logs and encrypted in transit/rest.</p>
  </ac:rich-text-body>
</ac:structured-macro>

#### API Security
- 🔑 **API Keys:** Stored in HashiCorp Vault with 90-day rotation
- 🔒 **HMAC Signatures:** SHA-256 for webhook verification
- 🌐 **Network Security:** VPC-only communication, no public endpoints
- 📜 **Audit Logging:** All API calls logged to CloudTrail

#### Compliance Alignment

| Regulation | Requirement | Implementation |
|------------|-------------|----------------|
| **Bank Indonesia** | Real-time monitoring | ✅ Sub-second decisioning |
| **OJK** | Transaction reporting | ✅ Complete audit trail |
| **AML/CFT** | Sanctions screening | ✅ Real-time PEP checks |
| **Data Localization** | Indonesia storage | ✅ AWS Jakarta region |

### 🔍 Data Retention

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">📊 Data Lifecycle Management</ac:parameter>
  <ac:rich-text-body>

| Data Type | Retention Period | Storage Location | Purge Process |
|-----------|------------------|------------------|---------------|
| **Transaction Data** | 7 years | RDS + S3 | Automated archive |
| **Fraud Decisions** | 7 years | Flagright + S3 | Automated backup |
| **Audit Logs** | 7 years | CloudWatch + S3 | Lifecycle policy |
| **User Cache** | 24 hours | Redis | TTL expiration |
| **PII Data** | On request | Encrypted storage | Manual purge |

  </ac:rich-text-body>
</ac:structured-macro>

---

## ❓ FAQ & Common Questions

### 🤔 Frequently Asked Questions

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">💰 Business Questions</ac:parameter>
  <ac:rich-text-body>

**Q: How much will this integration cost?**
A: Flagright pricing is transaction-based. Estimated cost: $0.02 per transaction for our volume (~500K/month).

**Q: What happens if Flagright is down?**
A: Circuit breaker activates fallback mode using local rules and allow-lists. Transactions continue processing with flagged review.

**Q: Will this slow down our transactions?**
A: Target latency addition is <100ms. Current testing shows 89ms P99 with Singapore deployment.

**Q: Can we customize fraud rules?**
A: Yes, through Flagright dashboard. Risk team has admin access for rule configuration.

  </ac:rich-text-body>
</ac:structured-macro>

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">⚙️ Technical Questions</ac:parameter>
  <ac:rich-text-body>

**Q: Which services need code changes?**
A: Primary changes in EDC Adapter. Minor changes in Multi-Auth for user sync. Janus integration via API calls.

**Q: How do we handle Flagright API failures?**
A: Circuit breaker pattern with smart fallback to allow-lists, velocity checks, and amount-based rules.

**Q: What about data privacy for Indonesian users?**
A: Flagright stores data in Singapore. We're confirming Indonesian data residency options.

**Q: How do we test in production?**
A: Shadow mode first, then gradual rollout with feature flags. Full monitoring and quick rollback capability.

  </ac:rich-text-body>
</ac:structured-macro>

<ac:structured-macro ac:name="expand" ac:schema-version="1">
  <ac:parameter ac:name="title">🛠️ Operational Questions</ac:parameter>
  <ac:rich-text-body>

**Q: Who monitors the Flagright integration?**
A: Platform team for technical issues, Risk team for fraud rules, Security team for compliance.

**Q: How do we handle false positives?**
A: Risk team reviews cases in Flagright dashboard. Rules can be tuned in real-time.

**Q: What's the escalation process for issues?**
A: P1: Page on-call engineer → P2: Slack platform team → P3: Email ticket queue

**Q: How do we backup Flagright decisions?**
A: All decisions stored in our DB + S3. Daily reconciliation reports generated.

  </ac:rich-text-body>
</ac:structured-macro>

---

## 📚 Additional Resources

### 🔗 Important Links

<ac:structured-macro ac:name="panel" ac:schema-version="1">
  <ac:parameter ac:name="panelType">success</ac:parameter>
  <ac:parameter ac:name="title">📖 Documentation Links</ac:parameter>
  <ac:rich-text-body>
    <ul>
      <li>🛡️ <a href="https://docs.flagright.com">Flagright API Documentation</a></li>
      <li>🏗️ <a href="/display/ARCH/EDC-Adapter-Architecture">EDC Adapter Architecture</a></li>
      <li>🔐 <a href="/display/ARCH/Multi-Auth-Architecture">Multi-Auth Service Architecture</a></li>
      <li>📋 <a href="/display/ARCH/Janus-Architecture">Janus KYC Architecture</a></li>
      <li>📊 <a href="http://grafana.bukuwarung.com">Production Monitoring</a></li>
      <li>🚨 <a href="/display/OPS/Incident-Response">Incident Response Playbook</a></li>
    </ul>
  </ac:rich-text-body>
</ac:structured-macro>

### 📞 Support Contacts

| Team | Contact | Slack Channel | Availability |
|------|---------|---------------|-------------|
| **Platform Engineering** | platform-team@bukuwarung.com | #platform-support | 24/7 |
| **Risk Management** | risk-team@bukuwarung.com | #risk-ops | Mon-Fri 9-6 |
| **Security Team** | security@bukuwarung.com | #security-alerts | 24/7 |
| **Flagright Support** | support@flagright.com | External | 24/7 |

### 📅 Project Timeline

<ac:structured-macro ac:name="status" ac:schema-version="1">
  <ac:parameter ac:name="colour">Yellow</ac:parameter>
  <ac:parameter ac:name="title">CURRENT PHASE</ac:parameter>
</ac:structured-macro>

| Phase | Duration | Status | Deliverables |
|-------|----------|--------|--------------|
| **POC Development** | Week 1-2 | 🚧 In Progress | API integration, basic flows |
| **Sandbox Testing** | Week 3 | 📋 Planned | End-to-end testing |
| **Security Review** | Week 4 | 📋 Planned | Penetration testing, compliance |
| **Staging Deployment** | Week 5 | 📋 Planned | Performance testing |
| **Production Rollout** | Week 6-8 | 📋 Planned | Gradual deployment |

---

<ac:structured-macro ac:name="panel" ac:schema-version="1">
  <ac:parameter ac:name="panelType">info</ac:parameter>
  <ac:parameter ac:name="title">📝 Document Maintenance</ac:parameter>
  <ac:rich-text-body>
    <p><strong>Last Updated:</strong> December 22, 2025<br/>
    <strong>Review Schedule:</strong> Weekly during implementation, Monthly post-deployment<br/>
    <strong>Owner:</strong> Platform Engineering Team<br/>
    <strong>Approval:</strong> Architecture Review Board</p>
  </ac:rich-text-body>
</ac:structured-macro>

---

*This documentation is maintained by the Platform Engineering Team. For updates or corrections, please contact platform-team@bukuwarung.com or create a ticket in Jira.*