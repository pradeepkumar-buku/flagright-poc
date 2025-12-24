# Create a Transaction Event API

## Endpoint
`POST https://sandbox.api.flagright.com/events/transaction`

## Overview
Transaction events are created after the initial transaction and are used to:
- Update the transaction state
- Update transaction details

## Mandatory Fields
1. `transactionState` - Current state of the transaction
2. `timestamp` - When the event occurred
3. `transactionId` - Unique transaction identifier
4. `eventId` - Unique event identifier

## Key Features
- Allows updating transaction lifecycle
- Provides mechanism for tracking transaction state changes
- Supports detailed metadata and device information

## Transaction States
- CREATED
- PROCESSING
- SENT
- EXPIRED
- DECLINED
- SUSPENDED
- REFUNDED
- SUCCESSFUL
- REVERSED

## Example Request Payload
```json
{
  "transactionState": "SUCCESSFUL",
  "timestamp": 1752526580000,
  "transactionId": "443dea26147a406b957d9ee3a1247b11",
  "eventId": "aaeeb166147a406b957dd9147a406b957",
  "eventDescription": "Transaction created"
}
```

## Authentication
Requires `x-api-key` header with API key

## Response
- 201 Created: Successful transaction event creation
- 400 Bad Request
- 401 Unauthorized
- 429 Too Many Requests

## SDK Support
Multiple language SDKs available, including:
- Python
- TypeScript
- Go
- Ruby
- Java
- PHP
- C#
- Swift