# RFC: Real-Time Fraud & Compliance Integration for EDC Adapter Service

## 📋 Document Information

|||
|---|---|
| **RFC Number** | RFC-2025-001 |
| **Authors** | Principal Backend Architecture Team |
| **Status** | (!) Draft |
| **Date** | December 22, 2025 |
| **Version** | 1.0 |

{panel:title=Reviewers|borderStyle=solid|borderColor=#ccc|titleBGColor=#f7f8f9|bgColor=#ffffff}
* Architecture Review Board
* Security & Compliance Team
* Payments Engineering Team
* Risk Management
* Product Operations
{panel}

---

## 🎯 Executive Summary

{info:title=Purpose}
BukuWarung is integrating Flagright's real-time compliance and fraud detection platform into the EDC Adapter Service to enable automated transaction screening, regulatory compliance, and fraud prevention across all payment processing channels.
{info}

### Business & Regulatory Drivers

* (/) **Regulatory Compliance:** Meet Bank Indonesia's requirements for real-time transaction monitoring and AML compliance
* (/) **Fraud Prevention:** Reduce fraud losses by 40% through real-time decisioning
* (/) **Operational Efficiency:** Automate manual review processes currently causing 2-3 hour delays
* (/) **Market Expansion:** Enable entry into high-risk merchant categories with adequate controls

### High-Level Solution
Integration of Flagright APIs into the EDC Adapter's hexagonal architecture, intercepting transactions at the domain layer for real-time screening while maintaining sub-500ms latency targets for synchronous flows.

{panel:title=Expected Outcomes|borderStyle=solid|borderColor=#14892c|titleBGColor=#e3fcef|bgColor=#f3f9f4}
* ✅ **Real-time fraud detection** on 100% of transactions
* ✅ **Automated compliance checks** reducing manual reviews by 85%
* ✅ **Complete audit trail** for regulatory reporting
* ✅ **Minimal latency impact** (<100ms added to transaction processing)
{panel}

---

## ❌ Problem Statement

{warning:title=Current Gaps}
* ⏰ **Batch Processing Lag:** Fraud detection occurs 6-24 hours post-transaction
* 👥 **Manual Review Bottleneck:** 15% of transactions require manual compliance review
* 📊 **Limited Risk Signals:** Only basic velocity checks without behavioral analysis
* 🔍 **Regulatory Exposure:** Lack of real-time AML screening for cross-border transfers
{warning}

### System Limitations
* **No Real-Time Decisioning:** Current batch systems cannot prevent fraudulent transactions
* **Fragmented Risk Data:** KYC (Janus) and transaction data not correlated in real-time
* **Reactive Approach:** Fraud identified only after financial loss occurs
* **Compliance Gaps:** Unable to block sanctioned entities in real-time

### Risk Assessment

||Risk Type||Impact||Severity||
| 💰 Financial Risk | $2.3M annual fraud losses | (x) Critical |
| 📋 Regulatory Risk | Potential fines up to $10M | (x) Critical |
| ⚙️ Operational Risk | Manual processes not scalable with 40% YoY growth | (!) High |
| 🏢 Reputational Risk | Merchant churn due to fraud incidents | (!) Medium |

---

## 🎯 Goals & Non-Goals

{expand:title=✅ Goals}
1. **Real-time fraud & compliance decisioning** within transaction flow
2. **Sub-100ms latency addition** to existing EDC processing times
3. **Zero disruption** to existing ISO 8583 message flows
4. **Complete auditability** of all risk decisions
5. **Graceful degradation** with fallback to allow-list mode
6. **Progressive rollout** capability with feature flags
7. **Unified risk scoring** across all transaction types
{expand}

{expand:title=❌ Non-Goals}
1. **Replacing payment routing logic** - EDC Adapter remains authoritative
2. **UI/Dashboard changes** - Using Flagright's console for operations
3. **Historical data backfill** - Only forward-looking transactions
4. **Merchant onboarding changes** - KYC remains with Janus
5. **Settlement process modifications** - Accounting service unchanged
6. **Batch reporting replacement** - Existing reports continue
{expand}

---

## 🏗️ System Architecture

### Transaction Types in Scope

||Transaction Type||Flagright Check||Timing||Decision Impact||
| Balance Inquiry | User verification only | Pre-processing | Block if user flagged |
| Transfer Inquiry | Full verification | Real-time | Block/Flag high-risk |
| Transfer Posting | Full verification + limits | Real-time | Block/Flag/Allow |
| Cash Withdrawal | Velocity + fraud checks | Real-time | Block suspicious |
| Reversal | Audit only | Post-processing | Log for investigation |

### Service Integration Matrix

||Service||Integration Type||Flagright Touchpoints||Data Flow||Timing||
| **EDC Adapter** | Primary | Transaction Verify API | Real-time screening | Synchronous |
| **Multi-Auth** | Secondary | User Create/Update API | User lifecycle | Async batch |
| **Janus** | Data Provider | Via EDC Adapter | KYC enrichment | Pre-transaction |
| **Accounting** | Event Consumer | Via Kafka | Reconciliation | Post-transaction |
| **Payment Service** | Event Producer | Via EDC Adapter | Settlement status | Async |
| **Banking Service** | Event Producer | Via EDC Adapter | Account events | Async |

{code:title=Architecture Flow|language=none}
┌─────────────────────────────────────────────────────────────────┐
│                        Client Applications                       │
├──────────┬───────────┬──────────────────┬──────────────────────┤
│   POS    │   Mobile  │   Web Dashboard  │    BukuAgen App     │
└──────┬───┴───────┬───┴──────────┬───────┴──────────┬───────────┘
       │           │              │                  │
       └───────────┴──────────────┴──────────────────┘
                           │
                    ┌──────▼──────┐
                    │ API Gateway │
                    └──────┬──────┘
                           │
       ┌───────────────────┼───────────────────┐
       │                   │                   │
┌──────▼──────┐    ┌───────▼──────┐    ┌──────▼──────┐
│ EDC Adapter │◄───►│  Multi-Auth  │◄───►│    Janus    │
└──────┬──────┘    └──────────────┘    └─────────────┘
       │
       │  ┌─────────────┐
       └──►│  Flagright  │
          │     API      │
          └─────────────┘
{code}

---

## 🔄 Transaction Flow

{expand:title=Transfer Processing Sequence}
1. **POS/ATM** → ISO 8583 Transfer Request → **EDC Adapter**
2. **EDC Adapter** → Validate credentials → **Multi-Auth**
3. **EDC Adapter** → Get KYC data → **Janus**
4. **EDC Adapter** → Check velocity → **Redis Cache**
5. **EDC Adapter** → POST /transactions/verify → **Flagright**
6. **Flagright** performs:
   * ML Risk Scoring
   * Rule Engine Evaluation
   * Sanctions Check
7. Decision handling:
   * ✅ **ALLOW**: Process transaction normally
   * 🚩 **FLAG**: Process with audit marker
   * 🚫 **BLOCK**: Decline transaction
   * ⏰ **TIMEOUT**: Apply fallback rules
{expand}

### ISO 8583 Response Mapping

||Flagright Decision||ISO Response Code||Action Taken||
| (/) ALLOW | 00 (Approved) | Process normally |
| (!) FLAG | 00 (Approved) | Process with audit flag |
| (x) BLOCK | 51 (Insufficient funds) | Mask as generic decline |
| (x) ERROR | 96 (System error) | Temporary failure |

---

## 🔌 API Integration

### Flagright Endpoints

||Operation||Endpoint||Method||Purpose||SLA||
| Verify Transaction | `/transactions/verify` | POST | Real-time screening | <300ms |
| Get Transaction | `/transactions/{id}` | GET | Status check | <100ms |
| Create Event | `/transaction-events` | POST | Update lifecycle | <200ms |
| Create User | `/users/consumer` | POST | User onboarding | <500ms |
| Batch Verify | `/batch/transactions/verify` | POST | Bulk processing | <5s |

{info:title=Idempotency Strategy}
* **Idempotency Key:** EDC transaction UUID
* **Request Deduplication:** API gateway level
* **Response Storage:** Redis with 24hr TTL
* **Correlation ID Format:** `edc_{service}_{timestamp}_{uuid}`
{info}

---

## 🔔 Webhooks & Events

### Event Types & Processing

||Event Type||Processing||SLA||Action||
| `case.created` | Async | 5min | Create support ticket |
| `case.updated` | Async | 5min | Update transaction status |
| `rule.triggered` | Real-time | 30sec | Alert operations team |
| `transaction.blocked` | Real-time | 30sec | Notify merchant |

{warning:title=Security Requirements}
* 🔒 **HMAC-SHA256** signature verification
* 🌐 **IP Allowlisting** for Flagright servers
* 🛡️ **TLS 1.3** minimum
* ⏰ **Request replay protection**
{warning}

---

## 📊 Performance & Monitoring

### Latency Budget

||Component||Budget||Measurement Point||
| EDC → Flagright | 100ms | API call |
| Flagright Processing | 150ms | Internal SLA |
| Response Handling | 50ms | Decision processing |
| **Total Added Latency** | **300ms** | End-to-end |

### Key Metrics

||Metric||Target||Alert Threshold||Priority||
| `flagright.latency.p99` | <300ms | >500ms | (x) P1 |
| `flagright.error.rate` | <0.1% | >1% | (x) P1 |
| `transaction.blocked.rate` | <5% | >10% | (!) P2 |
| `circuit.breaker.open` | 0 | >0 | (x) P1 |

---

## 🚀 Rollout Plan

{expand:title=Phase 1: Shadow Mode (Week 5)}
* 100% traffic shadowed
* No enforcement
* Collect metrics
{expand}

{expand:title=Phase 2: Pilot Merchants (Week 6)}
* 1% enforcement
* Selected low-risk merchants
* Monitor false positives
{expand}

{expand:title=Phase 3: Gradual Rollout (Week 7-8)}
* 10% → 25% → 50% → 100%
* Daily progression
* Rollback capability
{expand}

{panel:title=Success Criteria|borderStyle=solid|borderColor=#14892c|titleBGColor=#e3fcef|bgColor=#f3f9f4}
* ✅ Fraud rate reduction >30%
* ✅ False positive rate <2%
* ✅ Latency impact <100ms P99
* ✅ Zero critical incidents
* ✅ Operational team trained
{panel}

---

## ⚠️ Risks & Mitigations

||Risk||Probability||Impact||Mitigation||
| Latency SLA breach | (!) Medium | (!) High | Cache, async processing |
| False positive spike | (/) Low | (!) High | Gradual rollout, tuning |
| Data breach | (/) Low | (x) Critical | Encryption, access control |
| Regulatory non-compliance | (/) Low | (!) High | Compliance review |
| Vendor lock-in | (!) Medium | (!) Medium | Abstract interface design |

---

## 📚 References

* [Flagright API Documentation|https://docs.flagright.com]
* [EDC Adapter Architecture|/EDC-Adapter-Architecture.md]
* [Janus Architecture|/JANUS-ARCHITECTURE.md]
* [Multi-Auth Architecture|/MULTI_AUTH_ARCHITECTURE.md]
* [ISO 8583 Specification|https://www.iso.org/standard/31628.html]
* [Bank Indonesia Regulations|https://www.bi.go.id]

---

## 📞 Contact Information

||Team||Email||Slack||
| Architecture Team | architecture@bukuwarung.com | #arch-review-board |
| Platform Team | platform@bukuwarung.com | #platform-team |
| Flagright Support | support@flagright.com | External |

---

{note:title=Document Status}
**Status:** Draft  
**Version:** 1.0  
**Last Updated:** December 22, 2025  
**Next Review:** January 5, 2026
{note}