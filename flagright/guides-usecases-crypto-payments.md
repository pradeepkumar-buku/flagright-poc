# Crypto Payments with Flagright API

The document describes how the Flagright API can be used for compliance and anti-financial crime infrastructure in crypto transactions, covering three main transaction types:

## 1. On Ramp (Deposit)
- A user transfers money from an external fiat source to a crypto wallet
- Key characteristics:
  - `originUserId` is empty
  - `destinationUserId` is the user's ID
  - Involves transfer from fiat (e.g., bank, credit card) to cryptocurrency

## 2. Off Ramp (Withdrawal)
- A user transfers money from a crypto wallet to an external fiat source
- Key characteristics:
  - `originUserId` is the user's ID
  - `destinationUserId` is empty
  - Involves transfer from cryptocurrency to fiat (e.g., SWIFT transfer)

## 3. Crypto to Crypto Transfer
- Peer-to-peer transfer between cryptocurrency wallets
- Key characteristics:
  - Both `originUserId` and `destinationUserId` are populated
  - Both payment methods are wallet-type

## API Usage
For all transaction types, users make a `POST /transactions` API call to verify the transaction before processing. Each transaction requires:
- Unique `transactionId`
- Transaction `type`
- User IDs
- Amount details
- Payment method details
- Timestamp

**Note**: An API key is required to make these requests, available by contacting support@flagright.com.