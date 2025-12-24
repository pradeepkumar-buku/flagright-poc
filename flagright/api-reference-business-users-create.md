# Create a Business User API

## Endpoint Details
- **Method**: POST
- **URL**: `https://sandbox.api.flagright.com/business/users`
- **Content-Type**: `application/json`

## Mandatory Fields
1. `userId`: Unique identifier for the user
2. `legalEntity`: Business legal entity details
   - Requires at least `legalName` in `CompanyGeneralDetails`
3. `createdTimestamp`: UNIX timestamp in milliseconds

## Key Parameters
- Optional query parameters:
  - `lockCraRiskLevel`: Lock CRA risk level
  - `lockKycRiskLevel`: Lock KYC risk level
  - `validateUserId`: Validate user ID

## Response
- **Status Code**: 201 Created
- Returns:
  - `userId`
  - `riskScoreDetails`
  - `hitRules`
  - `executedRules`
  - `message`

## Authentication
- Requires `x-api-key` in request header

## Code Example (Python)
```python
client = Flagright(api_key="YOUR_API_KEY")
client.business_users.create(
    lock_cra_risk_level="true",
    lock_kyc_risk_level="true",
    validate_user_id="true",
    user_id="userId",
    created_timestamp=1.1,
    legal_entity=LegalEntity(
        company_general_details=CompanyGeneralDetails(
            legal_name="Ozkan Hazelnut Export JSC",
            business_industry=["Farming"],
            main_products_services_sold=["Hazelnut"],
        ),
    ),
)
```

## Reference
Full API documentation: https://docs.flagright.com/api-reference/api-reference/business-users/create