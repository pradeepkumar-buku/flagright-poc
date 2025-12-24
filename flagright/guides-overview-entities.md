# Entities

Flagright's core API consists of three main entities:

## Entities Overview
- Users
- Transactions
- Transaction Events

## User
A User represents an individual or business participating in system transactions. Users can be:
- Consumer: Individual using the product
- Business: Business using services resulting in payment transactions

### User Creation
- Create consumer users via [Create Consumer User](/api-reference/api-reference/consumer-users/create)
- Create business users via [Create Business User](/api-reference/api-reference/business-users/create)
- Each user has a unique `userId`

## Transaction
A Transaction represents value movement between payment modes, such as:
- Money transfer between bank accounts
- Digital wallet transfers
- Withdrawals
- Card-to-card transfers

### Transaction Details
- Contains timestamp
- User entity ID
- Origin & destination amounts
- Payment details
- Optional fields like transaction type and device metadata

### Transaction Verification
- Send transaction payload via [Verify Transaction](/api-reference/api-reference/transactions/verify)
- Each transaction has a unique `transactionId`

## Transaction Event
Transaction Events track state changes in a transaction's lifecycle.

### Key Characteristics
- Associated with a specific transaction via `transactionId`
- Contains `transactionState`
- Includes timestamp of event occurrence

### Transaction Lifecycle Management
- Default status after verification: `CREATED`
- Update status using [Create Transaction Event](/api-reference/api-reference/transaction-events/create)
- Optional lifecycle tracking for more complex use cases