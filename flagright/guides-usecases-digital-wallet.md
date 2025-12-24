# Digital Wallet

This document describes three types of transactions for a digital wallet using the Flagright API:

## 1. Deposit Transaction
- Money transferred from external source (bank, credit card) to wallet
- `originUserId` is empty
- `destinationUserId` is the user's ID
- Requires API key for transaction verification

Example payload includes:
- Transaction ID
- Transaction type (DEPOSIT)
- Origin and destination amount details
- Payment method details (SWIFT, wallet)

## 2. Withdrawal Transaction
- Money transferred from wallet to external source
- `originUserId` is the user's ID
- `destinationUserId` is empty
- Requires API key for transaction verification

Example payload includes:
- Transaction ID
- Transaction type
- Origin and destination amount details
- Payment method details (wallet, SWIFT)

## 3. Wallet to Wallet Transfer
- Peer-to-peer transfer between two wallet users
- `originUserId` is sender's user ID
- `destinationUserId` is recipient's user ID
- Both payment methods are wallet type

Example payload includes:
- Transaction ID
- Transaction type
- Origin and destination user IDs
- Amount and currency details
- Wallet payment method details

Note: All transactions require an API call to `POST /transactions` for verification, with a specific JSON payload structure.