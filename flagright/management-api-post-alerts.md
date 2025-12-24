# Alert - Create API Endpoint

## Endpoint Details
- **Method**: POST
- **URL**: `https://sandbox.api.flagright.com/management/alerts`
- **Content-Type**: `application/json`

## Key Request Requirements
- Requires `x-api-key` header
- Mandatory fields in payload:
  - `alertId` (string)
  - `createdTimestamp` (number)
  - `caseId` (string)
  - `priority` (P1-P4)
  - `ruleDetails` (object with specific properties)

## Priority Levels
- P1
- P2
- P3
- P4

## Rule Actions
- ALLOW
- FLAG
- BLOCK
- SUSPEND

## Rule Natures
- AML
- FRAUD
- CTF
- SCREENING

## Response Codes
- 200: Successful alert creation
- 400: Bad Request

## Code Examples
The page provides SDK code examples in multiple languages:
- Python
- JavaScript
- Go
- Ruby
- Java
- PHP
- C#
- Swift

Each example demonstrates how to construct the API request with the required headers and payload structure.

## Additional Notes
- The API uses a comprehensive OpenAPI 3.1.1 specification
- Supports complex alert creation with optional metadata like tags, assignments, and entity details