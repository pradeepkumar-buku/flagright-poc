# Remittance Payments with Flagright API

This document outlines how the Flagright API can be used as a compliance and anti-financial crime infrastructure for remittance payment providers.

## Key Components

### Business Entities
- Represented as `Business` entity in the Flagright API
- Created using the [Create business API](https://docs.flagright.com/api-reference/api-reference/business-users/create)
- Requires an API key for access

### Users
- Consumer users represented as `Consumer` entity
- Created via `POST /consumer/users` endpoint
- Includes details like contact information, legal documents, and personal details

### Transaction Types

#### Money Out of Country
- Primary transaction type
- Transfers money from home country to another payment instrument
- Uses `POST /transactions` endpoint
- Includes:
  - Origin and destination payment details
  - Transaction amount and currency
  - User IDs

#### Money Into Country
- Allows receiving international payments
- May have limited origin user information
- Uses same `POST /transactions` endpoint
- Tracks incoming international transfers

## Example API Calls

The document provides detailed cURL examples for:
- Creating business users
- Creating consumer users
- Submitting outgoing and incoming transactions

**Note**: API calls require an API key, available by contacting support@flagright.com.

## Additional Resources
- Case study on international student payments available at: https://www.flagright.com/case-study/transforming-international-student-payments-nexpays-journey-to-real-time-transactions