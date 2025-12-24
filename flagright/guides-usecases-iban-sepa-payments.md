# IBAN/SEPA Payments

SEPA (Single Euro Payments Area) enables standardized euro-denominated payments across participating European countries using IBANs (International Bank Account Numbers). Platforms processing SEPA payments must ensure transactions meet regulatory compliance and anti-financial crime requirements.

## Prerequisites

Before using the Flagright API for real-time transaction monitoring of SEPA payments, complete these setup steps:

1. **Security and authentication**
   - Get API key in Flagright console
   - Include API key in x-api-key header
   - Use HTTPS for all requests
   - Set up required endpoints

2. **Set up Rules and Risk factor configurations**
   - Configure Risk factors in Flagright console
   - Define transaction monitoring behaviors
   - Set up rules like "High risk country" or transaction amount thresholds

3. **Prepare payment data**
   - Collect and format payment details
   - Ensure compliance with payment standards

## Key Sections

### Entity Onboarding

#### Business Onboarding
Use the Create Business User endpoint to onboard business entities for SEPA payments.

#### Consumer User Onboarding
Use the Create Consumer User endpoint to onboard individual users making SEPA payments.

### Transaction Scenarios

The guide covers three primary SEPA transaction scenarios:
1. Incoming SEPA Transaction
2. Outgoing SEPA Payment
3. Cross-Border SEPA Payment to Non-Euro Country

### Response Structure

Key response components include:
- Transaction status (ALLOW, FLAG, SUSPEND, BLOCK)
- Risk score details
- Executed rules
- Hit rules

### Webhook Integration

Webhooks notify your system of events from Flagright, including:
- User/transaction state changes
- New alerts
- Case closures

### Implementation Flow

The data flow involves:
1. Pre-Transaction API call
2. Risk assessment
3. Transaction processing
4. Post-transaction event reporting

## Error Handling

API response codes include:
- 200: Successful
- 400: Bad request
- 401: Unauthorized
- 403: Forbidden