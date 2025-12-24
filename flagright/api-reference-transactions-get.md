# Retrieve a Transaction API

## Endpoint
`GET https://sandbox.api.flagright.com/transactions/{transactionId}`

## Description
This endpoint allows retrieving a specific transaction's complete payload and rule execution results by providing a unique transaction identifier.

## Request Parameters
- `transactionId` (path, required): Unique identifier for the transaction
- `x-api-key` (header, required): API authentication key

## Response
- 200 OK: Returns transaction details with rules result
- Possible error responses: 400 (Bad Request), 401 (Unauthorized), 429 (Too Many Requests)

## Key Response Components
- Transaction type
- Transaction state
- Origin and destination payment details
- Executed rules
- Hit rules
- Transaction risk scoring
- Metadata

## Authentication
Requires an API key in the `x-api-key` header

## SDK Examples
The page provides code examples for multiple programming languages including:
- Python
- TypeScript
- Go
- Ruby
- Java
- PHP
- C#
- Swift

## OpenAPI Specification
A comprehensive YAML specification is included, detailing schemas, parameters, and response structures for the transaction retrieval endpoint.