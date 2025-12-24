# Bulk Create Transactions API

## Endpoint Details
- **Method**: POST
- **URL**: `https://sandbox.api.flagright.com/batch/transactions`
- **Content-Type**: `application/json`

## API Overview
The Bulk Create Transactions endpoint allows users to submit multiple transactions in a single API call. It supports validation of origin and destination user IDs and provides comprehensive transaction details.

## Key Parameters
- `validateOriginUserId`: Boolean to validate origin user ID (default: true)
- `validateDestinationUserId`: Boolean to validate destination user ID (default: true)
- `x-api-key`: Required API authentication header

## Request Structure
The request requires a `data` array containing transaction objects with mandatory fields:
- `type`: Transaction type
- `transactionId`: Unique transaction identifier
- `timestamp`: Transaction timestamp

## Response Types
- `201 Created`: Successful transaction batch processing
- `400 Bad Request`
- `401 Unauthorized`
- `429 Too Many Requests`

## Response Details
The batch response includes:
- `status`: Transaction batch processing status
- `batchId`: Unique batch identifier
- `successful`: Number of successfully processed transactions
- `failed`: Number of failed transactions
- `failedRecords`: Details of failed transaction records

## SDK Language Support
The API provides code examples for multiple programming languages:
- Python
- TypeScript
- Go
- Ruby
- Java
- PHP
- C#
- Swift

## Authentication
Requires an API key passed in the `x-api-key` header for authentication.