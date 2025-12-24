# Case - List API

## Endpoint
`GET https://sandbox.api.flagright.com/management/cases`

## Overview
This API endpoint retrieves a list of cases from the Flagright management system.

## Authentication
Requires an API key in the `x-api-key` header.

## Query Parameters
Optional parameters include:
- `start`: Starting point for pagination
- `pageSize`: Number of results per page
- `sortBy`: Sort cases by (options: createdTimestamp, updatedAt, caseId, priority)
- `sortOrder`: Sort direction (asc/desc)
- `filterCaseStatus`: Filter by case status
- `filterPriority`: Filter by case priority
- `filterCaseSource`: Filter by case source
- `filterAfterCreatedTimestamp`: Filter cases created after timestamp
- `filterBeforeCreatedTimestamp`: Filter cases created before timestamp

## Response
Returns a `CasesListResponse` object with:
- `total`: Total number of cases
- `data`: Array of `Case` objects

## Case Object Highlights
Key properties include:
- `caseId`
- `caseType`
- `caseStatus`
- `createdTimestamp`
- `priority`
- `caseUsers`
- `paymentDetails`
- `alerts`
- `comments`

## Code Examples
The page provides implementation examples in multiple languages including Python, JavaScript, Go, Ruby, Java, PHP, C#, and Swift, demonstrating how to make the API request with an API key.