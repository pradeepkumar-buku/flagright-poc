# Flagright Documentation

This directory contains comprehensive documentation scraped from [docs.flagright.com](https://docs.flagright.com), organized into clear sections for easy navigation and reference.

## 📋 Documentation Sections

### 🎯 Overview & Getting Started
- **[Introduction](guides-overview-introduction.md)** - Core concepts and API characteristics
- **[Entities](guides-overview-entities.md)** - Users, Transactions, and Transaction Events
- **[Getting Started](api-reference-getting-started.md)** - SDK setup and Postman collections

### 🔗 Webhooks
- **[Webhook Introduction](guides-webhooks-introduction.md)** - Real-time notifications with HTTPS/JSON
- **[Subscribe to Webhooks](guides-webhooks-subscribe.md)** - Implementation and IP allowlisting
- **[Webhook Signatures](guides-webhooks-signatures.md)** - HMAC SHA-256 verification for security

### 💼 Use Cases & Integration Guides
- **[Crypto Payments](guides-usecases-crypto-payments.md)** - On-ramp, off-ramp, and crypto-to-crypto transfers
- **[Remittance Payments](guides-usecases-remittance-payments.md)** - Cross-border payment compliance
- **[Account-to-Account Payments](guides-usecases-account-to-account-payments.md)** - A2A payment infrastructure
- **[Card Payments](guides-usecases-card-payments.md)** - Card transaction monitoring and compliance
- **[SWIFT Payments](guides-usecases-swift-payments.md)** - International wire transfer compliance
- **[IBAN/SEPA Payments](guides-usecases-iban-sepa-payments.md)** - European payment area transactions
- **[Digital Wallet](guides-usecases-digital-wallet.md)** - Wallet deposits, withdrawals, and P2P transfers

### 🔌 API Reference
#### Transaction APIs
- **[Verify Transaction](api-reference-transactions-verify.md)** - POST /transactions endpoint for compliance checks
- **[Get Transaction](api-reference-transactions-get.md)** - Retrieve transaction details and rule results
- **[Create Transaction Event](api-reference-transaction-events-create.md)** - Update transaction lifecycle status

#### User Management APIs
- **[Create Consumer User](api-reference-consumer-users-create.md)** - Individual user onboarding and verification
- **[Create Business User](api-reference-business-users-create.md)** - Business entity compliance verification

#### Batch Operations
- **[Bulk Verify Transactions](api-reference-batch-verify-transaction.md)** - Process multiple transactions in single API call

### ⚙️ Management API
- **[List Cases](management-api-get-cases.md)** - Retrieve compliance cases with filtering and pagination
- **[List Rules](management-api-get-rules.md)** - Access rule templates and configurations
- **[Create Alert](management-api-post-alerts.md)** - Generate compliance alerts with priority levels

## 🏗️ API Architecture Overview

### Core Entities
1. **Users** - Consumer individuals and business entities
2. **Transactions** - Value transfers between payment methods
3. **Transaction Events** - State changes in transaction lifecycle

### Key Features
- **REST-based** with predictable resource-oriented URLs
- **JSON-encoded** request and response bodies
- **HTTPS mandatory** for all requests
- **API key authentication** required
- **Multi-language SDK support** (Python, Node.js, Java, Go, etc.)

### Authentication
All API requests require the `x-api-key` header with a valid API key. Contact support@flagright.com for API access.

### Supported Payment Methods
- Card, Bank Account, IBAN, ACH, SWIFT
- Wallet, UPI, Cash, Check, NPP
- Cryptocurrency wallets

### Transaction States
- CREATED, PROCESSING, SENT, EXPIRED, DECLINED
- SUSPENDED, REFUNDED, SUCCESSFUL, REVERSED

## 🌐 Environment URLs
- **Sandbox**: `https://sandbox.api.flagright.com`
- **Production**: `https://api.flagright.com`

## 📚 Additional Resources
- [Flagright SDKs](https://docs.flagright.com/api-reference/introduction/getting-started)
- [Postman Collection](https://www.postman.com/lively-firefly-529317/workspace/flagright-postman/collection/22625333-ce50b5a0-8e20-4238-adcb-27b768ba6fd6)
- [OpenAPI Specifications](https://docs.flagright.com/api-reference/introduction/getting-started) (FRAML API & Management API)

## 🔐 Security & Compliance
- **API Keys**: Keep secure, never share in public repositories or client-side code
- **Webhook Signatures**: Use HMAC SHA-256 verification
- **HTTPS Only**: All requests must use secure connections
- **IP Allowlisting**: Available for webhook endpoints

---

*Documentation scraped from docs.flagright.com on December 19, 2025*
*Total pages captured: 23 across all major documentation sections*