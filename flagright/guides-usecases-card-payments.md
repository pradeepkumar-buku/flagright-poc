# Card Payments Integration Guide with Flagright API

## Overview

This comprehensive guide covers card payment integration with the Flagright API, focusing on three primary transaction flows:

1. User to External Party (Outgoing)
2. External Party to User (Incoming)
3. User to User (Internal)

## Key Prerequisites

To integrate the Flagright API for card payment monitoring, complete these setup steps:

### Security and Authentication
- Obtain API key from Flagright console
- Use HTTPS for all requests
- Securely store API key
- Set up required endpoints

### Configuration
- Configure risk factors in Flagright console
- Define transaction monitoring rules
- Prepare detailed card payment data

## Transaction Scenarios

### 1. User to External Party (Outgoing)
**Use Cases**:
- Card purchases
- ATM withdrawals
- External account transfers

### 2. External Party to User (Incoming)
**Use Cases**:
- Account deposits
- Refunds
- Incoming transfers

## Response Structure

The API response includes:
- Transaction status (ALLOW, FLAG, SUSPEND, BLOCK)
- Risk scores
- Executed rules
- Specific rule triggers

## Key Implementation Flow

1. **Pre-Transaction**
   - Call Transactions API
   - Review risk assessment response
   - Process approved transactions

2. **Post-Transaction**
   - Update transaction status
   - Report changes
   - Use webhooks for notifications

## Error Handling

Standard HTTP response codes:
- 200: Successful
- 400: Bad request
- 401: Unauthorized
- 403: Forbidden
- 429: Rate limit
- 500: Server error

The guide provides detailed code examples and JSON payloads for each integration step, making it a comprehensive reference for implementing card payment monitoring with Flagright API.