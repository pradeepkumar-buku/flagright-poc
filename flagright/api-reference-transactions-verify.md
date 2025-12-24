# Flagright Transaction Verification API

## Overview
The Flagright Transaction Verification API allows users to verify transactions by sending detailed transaction information for compliance and risk assessment.

## Key Endpoint Details
- **Endpoint**: `POST https://sandbox.api.flagright.com/transactions`
- **Purpose**: Verify and analyze transaction details for compliance checks

## Key Transaction Payload Fields

### Required Fields
- `type`: Transaction type (e.g., `DEPOSIT`, `WITHDRAWAL`, `TRANSFER`)
- `transactionId`: Unique transaction identifier
- `timestamp`: UNIX timestamp in milliseconds
- `originUserId`: Identifier of the sending user
- `destinationUserId`: Identifier of the receiving user

### Optional Detailed Fields
- `originAmountDetails`: Transaction amount and currency details
- `destinationAmountDetails`: Destination transaction amount details
- `originPaymentDetails`: Payment method information for origin
- `destinationPaymentDetails`: Payment method information for destination
- `deviceData`: Device information for transaction origin and destination

## Response Details
The API returns:
- Transaction status
- Risk scoring details
- Executed compliance rules
- Hit rules information

## Supported Payment Methods
- Card
- Bank Account
- IBAN
- ACH
- SWIFT
- Wallet
- UPI
- Cash
- Check
- NPP

## Authentication
Requires `x-api-key` header for API access

## Code Examples
The documentation provides SDK code examples in multiple languages:
- Python
- TypeScript
- Go
- Ruby
- Java
- PHP
- C#
- Swift

## Compliance Considerations
The API helps organizations:
- Verify transaction details
- Perform risk assessments
- Check against sanctions
- Monitor transaction patterns