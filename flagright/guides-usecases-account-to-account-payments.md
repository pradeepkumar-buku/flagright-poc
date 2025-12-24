# Account to Account (A2A) Payments with Flagright API

## Overview
This document explains how the Flagright API can be used for compliance and anti-financial crime infrastructure in Account to Account (A2A) payment systems.

## Key Components

### Merchants
- Represented as `Business` entity in Flagright API
- Created using [Create business API](https://docs.flagright.com/api-reference/api-reference/business-users/create)
- Requires API key for authentication

### Users
- Optional user creation for consumer details
- Use `POST /consumer/users` endpoint if capturing end-user information

### Transaction Types

1. User to Merchant (U2M)
   - User transfers money to merchant's bank account
   - `originUserId` typically empty
   - Verified via `POST /transactions` endpoint

2. Merchant to User (Refund)
   - Merchant initiates payment back to user
   - `destinationUserId` typically empty
   - Verified via `POST /transactions` endpoint

3. Merchant to Merchant (M2M)
   - Direct transfers between business entities
   - Both `originUserId` and `destinationUserId` specified
   - Verified via `POST /transactions` endpoint

## Key API Endpoints
- `POST /business/users`
- `POST /consumer/users`
- `POST /transactions`

## Authentication
- Requires API key
- Contact support@flagright.com for access

## Example Transaction Payload
Includes details like:
- Transaction ID
- Transaction type
- Amount details
- Payment method
- Bank information (IBAN, BIC)

Note: Detailed code examples are provided in the original document for each transaction type.