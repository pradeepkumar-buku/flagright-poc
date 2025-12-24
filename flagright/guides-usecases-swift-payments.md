# SWIFT Payments Integration Guide with Flagright API

## Overview

This guide demonstrates how to use Flagright's real-time API infrastructure for implementing compliance workflows for SWIFT payments, covering:

- Cross-border payment monitoring
- Compliance and AML risk prevention
- Real-time transaction verification

## Key Prerequisites

1. **Security and Authentication**
   - Obtain API key from Flagright console
   - Use HTTPS for all requests
   - Securely store API key

2. **Rules Configuration**
   - Configure risk factors in Flagright console
   - Define transaction monitoring behaviors
   - Set up rules for risk detection

3. **Payment Data Preparation**
   - Collect and format payment details
   - Ensure compliance with payment standards

## Integration Scenarios

### 1. Outbound SWIFT Transfer

Demonstrates transferring funds from a user's account to an external beneficiary.

```json
{
  "transactionId": "78912345abcdef0123456789",
  "type": "TRANSFER",
  "originUserId": "96647cfd9e8fe66ee0f3362e011e34e8",
  "originAmountDetails": {
    "country": "BG",
    "transactionAmount": 10000,
    "transactionCurrency": "EUR"
  }
}
```

### 2. Inbound SWIFT Transfer

Shows receiving a payment from an external sender.

```json
{
  "transactionId": "12345789abcdef0987654321",
  "type": "DEPOSIT",
  "destinationUserId": "96647cfd9e8fe66ee0f3362e011e34e8",
  "originAmountDetails": {
    "country": "BG",
    "transactionAmount": 10000,
    "transactionCurrency": "USD"
  }
}
```

## Response Structure

The API response includes:
- Transaction status (ALLOW, FLAG, SUSPEND, BLOCK)
- Risk scores and levels
- Executed rules
- Triggered rule details