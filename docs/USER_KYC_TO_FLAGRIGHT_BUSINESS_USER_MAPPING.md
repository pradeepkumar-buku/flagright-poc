# User & KYC Data to FlagRight Business User Creation Field Mapping

This document maps fields from User & KYC sample data to FlagRight's Business User Creation API schema.

## Data Categories in Sample

1. **Janus Accounts** - Basic accounts with minimal KYC (NON_KYC tier)
2. **Accounts** - Full accounts with KYC/KYB verification and business details

## Core Field Mappings

### Required Fields for FlagRight

| FlagRight Field | Source Field(s) | Transformation Notes |
|----------------|----------------|---------------------|
| `userId` | `account_id` | Direct mapping from account UUID |
| `createdTimestamp` | `created_at` | Convert ISO 8601 to UNIX timestamp in milliseconds |
| `legalEntity.companyGeneralDetails.legalName` | `metadata.account_name` | Extract from parsed metadata JSON |

### Legal Entity - Company General Details

| FlagRight Field | Source Field(s) | Notes |
|----------------|----------------|-------|
| `legalEntity.companyGeneralDetails.legalName` | `metadata.account_name` | Individual name as business legal name |
| `legalEntity.companyGeneralDetails.businessIndustry` | Static: ["FINANCIAL_SERVICES"] | Based on payment processing context |
| `legalEntity.companyGeneralDetails.userSegment` | Derived from `metadata.kyc_tier` | Map tier to segment: SUPREME→ENTERPRISE, ADVANCED→SME, NON_KYC→STARTUP |
| `legalEntity.companyGeneralDetails.operatingCountries` | Static: ["ID"] | Indonesian operations |

### KYC Tier to User Segment Mapping

| KYC Tier | FlagRight User Segment | Description |
|----------|----------------------|-------------|
| `SUPREME` | `ENTERPRISE` | Highest tier with manual verification |
| `ADVANCED` | `SME` | Advanced verification level |
| `NON_KYC` | `STARTUP` | Basic tier with minimal verification |

### Legal Entity - Company Registration Details

| FlagRight Field | Source Field(s) | Notes |
|----------------|----------------|-------|
| `legalEntity.companyRegistrationDetails.registrationNumber` | `metadata.account_nik` | Use NIK (Indonesian ID) as registration |
| `legalEntity.companyRegistrationDetails.countryOfRegistration` | Static: "ID" | Indonesia |

### Contact Details

| FlagRight Field | Source Field(s) | Notes |
|----------------|----------------|-------|
| `legalEntity.contactDetails.emails[0].emailId` | `metadata.account_email` | Primary business email |
| `legalEntity.contactDetails.emails[0].emailType` | Static: "BUSINESS" | Business email type |
| `legalEntity.contactDetails.phoneNumbers[0].phoneNumber` | `partner_id` | Partner ID appears to be phone number |
| `legalEntity.contactDetails.phoneNumbers[0].phoneType` | Static: "BUSINESS" | Business phone type |

### Tags for Additional Metadata

```json
[
  {"key": "tenant_id", "value": "[Source: tenant_id]"},
  {"key": "partner_id", "value": "[Source: partner_id]"},
  {"key": "kyc_tier", "value": "[Source: metadata.kyc_tier]"},
  {"key": "kyc_status", "value": "[Source: metadata.kyc_status]"},
  {"key": "kyc_source", "value": "[Source: metadata.kyc_source]"},
  {"key": "kyb_status", "value": "[Source: metadata.kyb.status]"},
  {"key": "kyb_flow", "value": "[Source: metadata.kyb.kyb_flow]"},
  {"key": "kyb_version", "value": "[Source: metadata.kyb.kyb_version]"},
  {"key": "ktp_check_id", "value": "[Source: metadata.ktp_check_id]"},
  {"key": "selfie_check_id", "value": "[Source: metadata.selfie_check_id]"},
  {"key": "approver_email", "value": "[Source: metadata.kyb.approver_email]"},
  {"key": "account_status", "value": "[Source: status]"}
]
```

## KYC/KYB Status Mappings

### KYC Status Mapping
| Source KYC Status | Description |
|------------------|-------------|
| `INITIAL` | Initial KYC state |
| `VERIFIED` | KYC verification completed |

### KYB Status Mapping  
| Source KYB Status | Description |
|------------------|-------------|
| `MANUALLY_VERIFIED` | Business verification approved manually |
| `MANUALLY_REJECTED` | Business verification rejected manually |

## Sample Transformations

### Sample 1: Supreme Tier Business User

#### Source Data (KYC Verified Business)
```json
{
  "account_id": "a6f1be70-8b4d-4df4-a828-e5b64d6ceb8e",
  "partner_id": "87772850209",
  "status": "ACTIVE",
  "created_at": "2025-12-23T04:43:29.568Z",
  "metadata": {
    "kyb": {
      "status": "MANUALLY_VERIFIED",
      "kyb_flow": "PAYMENTS",
      "kyb_version": "V2",
      "approver_email": "mai.nurman@bukuwarung.com"
    },
    "kyc_tier": "SUPREME",
    "kyc_status": "VERIFIED",
    "account_nik": "3526182311990001",
    "account_name": "M ROSUL",
    "account_email": "87772850209@gmail.com"
  }
}
```

#### Mapped FlagRight Business User Request
```json
{
  "userId": "a6f1be70-8b4d-4df4-a828-e5b64d6ceb8e",
  "createdTimestamp": 1735024409568,
  "legalEntity": {
    "companyGeneralDetails": {
      "legalName": "M ROSUL",
      "businessIndustry": ["FINANCIAL_SERVICES"],
      "userSegment": "ENTERPRISE",
      "operatingCountries": ["ID"]
    },
    "companyRegistrationDetails": {
      "registrationNumber": "3526182311990001",
      "countryOfRegistration": "ID"
    },
    "contactDetails": {
      "emails": [
        {
          "emailId": "87772850209@gmail.com",
          "emailType": "BUSINESS"
        }
      ],
      "phoneNumbers": [
        {
          "phoneNumber": "87772850209",
          "phoneType": "BUSINESS"
        }
      ]
    }
  },
  "tags": [
    {"key": "tenant_id", "value": "3c58c08d-ac83-4781-b692-56b6a4118b4f"},
    {"key": "partner_id", "value": "87772850209"},
    {"key": "kyc_tier", "value": "SUPREME"},
    {"key": "kyc_status", "value": "VERIFIED"},
    {"key": "kyc_source", "value": "VIDA"},
    {"key": "kyb_status", "value": "MANUALLY_VERIFIED"},
    {"key": "kyb_flow", "value": "PAYMENTS"},
    {"key": "kyb_version", "value": "V2"},
    {"key": "approver_email", "value": "mai.nurman@bukuwarung.com"},
    {"key": "account_status", "value": "ACTIVE"}
  ]
}
```

### Sample 2: Non-KYC Basic User

#### Source Data (Janus Account)
```json
{
  "account_id": "08657295-0fe8-482f-8afc-b6105b35658e",
  "partner_id": "82315934182",
  "status": "ACTIVE",
  "created_at": "2025-12-23T05:00:54.440Z",
  "metadata": {
    "kyc_tier": "NON_KYC",
    "kyc_status": "INITIAL"
  }
}
```

#### Mapped FlagRight Business User Request
```json
{
  "userId": "08657295-0fe8-482f-8afc-b6105b35658e",
  "createdTimestamp": 1735026054440,
  "legalEntity": {
    "companyGeneralDetails": {
      "legalName": "Business User 82315934182",
      "businessIndustry": ["FINANCIAL_SERVICES"],
      "userSegment": "STARTUP",
      "operatingCountries": ["ID"]
    },
    "contactDetails": {
      "phoneNumbers": [
        {
          "phoneNumber": "82315934182",
          "phoneType": "BUSINESS"
        }
      ]
    }
  },
  "tags": [
    {"key": "tenant_id", "value": "3c58c08d-ac83-4781-b692-56b6a4118b4f"},
    {"key": "partner_id", "value": "82315934182"},
    {"key": "kyc_tier", "value": "NON_KYC"},
    {"key": "kyc_status", "value": "INITIAL"},
    {"key": "account_status", "value": "ACTIVE"}
  ]
}
```

## Implementation Notes

1. **Legal Name Fallback**: When `account_name` is not available, use "Business User {partner_id}" as fallback
2. **Phone Number Format**: Partner IDs appear to be Indonesian phone numbers
3. **Registration Numbers**: NIK (Indonesian National ID) used as business registration number
4. **Business Industry**: Default to "FINANCIAL_SERVICES" based on payment processing context
5. **Country Codes**: All operations appear to be in Indonesia ("ID")
6. **Timestamp Conversion**: Convert ISO 8601 to UNIX milliseconds for `createdTimestamp`

## Data Quality Considerations

- **Missing Company Names**: Some accounts may not have `account_name` in metadata
- **Phone Number Validation**: Partner IDs should be validated as proper Indonesian phone numbers
- **Email Availability**: Not all accounts have verified email addresses
- **KYB Data**: Only accounts with business verification have KYB status information
- **Verification Status**: Track both KYC individual and KYB business verification statuses separately

## Verification Flow Mapping

| Verification Type | Source Field | FlagRight Representation |
|------------------|-------------|------------------------|
| Individual KYC | `metadata.kyc_status` | Captured in tags for audit trail |
| Business KYB | `metadata.kyb.status` | Primary business verification status |
| Document Checks | `metadata.ktp_check_id`, `metadata.selfie_check_id` | Reference IDs in tags |
| Manual Review | `metadata.kyb.approver_email` | Approver information in tags |