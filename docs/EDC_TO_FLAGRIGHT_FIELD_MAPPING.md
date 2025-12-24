# EDC Transaction Data to FlagRight Transaction Verify Request Field Mapping

This document maps fields from EDC transaction sample data to FlagRight's Transaction Verify Request schema.

## Transaction Categories in EDC Data

1. **Balance Inquiry** - Account balance checks
2. **Transfer Posting** - Includes CASH_WITHDRAWAL and POSTING transactions

## Core Field Mappings

### Required Fields for FlagRight

| FlagRight Field | EDC Source Field(s) | Transformation Notes |
|----------------|-------------------|---------------------|
| `type` | `type` | Map EDC transaction types: `INQUIRY` → `INQUIRY`, `CASH_WITHDRAWAL` → `WITHDRAWAL`, `POSTING` → `TRANSFER` |
| `transactionId` | `id` | Direct mapping from EDC transaction UUID |
| `timestamp` | `created_at` | Convert ISO 8601 string to UNIX timestamp in milliseconds |

### Amount Details Mapping

#### originAmountDetails (Required)
| FlagRight Field | EDC Source Field(s) | Notes |
|----------------|-------------------|-------|
| `transactionAmount` | `amount` | Convert string to number (e.g., "170000" → 170000) |
| `transactionCurrency` | Static: "IDR" | All EDC transactions appear to be in Indonesian Rupiah |
| `country` | Static: "ID" | Derived from merchant location data |

#### destinationAmountDetails (Required)
- Same as originAmountDetails for single-currency transactions

### User Information

| FlagRight Field | EDC Source Field(s) | Notes |
|----------------|-------------------|-------|
| `originUserId` | `user_id` | Direct mapping from EDC user ID |
| `destinationUserId` | `dest_acc_no` | For transfer transactions; null for withdrawals |

### Payment Details

#### originPaymentDetails (Optional)
```json
{
  "method": "CARD",
  "card": {
    "cardNumber": "[EDC: card_number with masking]",
    "expiryMonth": "[Derived from track2Data/expiry]",
    "expiryYear": "[Derived from track2Data/expiry]",
    "cardType": "DEBIT"
  }
}
```

**EDC Source Fields:**
- `card_number` → `card.cardNumber`
- `track_2_data` or parsed `expiry` → `card.expiryMonth/Year`

#### destinationPaymentDetails (Optional)
For transfer transactions:
```json
{
  "method": "BANK_ACCOUNT",
  "bankAccount": {
    "accountNumber": "[EDC: dest_acc_no]",
    "routingNumber": "[EDC: dest_bank_code]"
  }
}
```

### Device Information

#### originDeviceData (Optional)
```json
{
  "deviceId": "[EDC: terminal_id]",
  "ipAddress": null,
  "location": {
    "country": "ID",
    "region": "[Parsed from acceptorNameLocation]"
  },
  "metadata": {
    "deviceBrand": "[EDC: metadata.device.brand]",
    "deviceModel": "[EDC: metadata.device.model]",
    "serialNumber": "[EDC: metadata.device.serial_number]",
    "appVersion": "[EDC: metadata.app_instance.x_edc_app_version_code]"
  }
}
```

**EDC Source Fields:**
- `terminal_id` → `deviceId`
- `metadata.device.brand` → `metadata.deviceBrand`
- `metadata.device.model` → `metadata.deviceModel`
- `metadata.device.serial_number` → `metadata.serialNumber`
- `metadata.app_instance.x_edc_app_version_code` → `metadata.appVersion`

### Additional Metadata

#### tags (Optional)
```json
[
  {"key": "merchant_id", "value": "[EDC: merchant_id]"},
  {"key": "terminal_id", "value": "[EDC: terminal_id]"},
  {"key": "stan", "value": "[EDC: stan]"},
  {"key": "invoice_number", "value": "[EDC: invoice_number]"},
  {"key": "processing_code", "value": "[EDC: processing_code]"},
  {"key": "pos_entry_mode", "value": "[EDC: pos_entry_mode]"},
  {"key": "provider", "value": "[EDC: provider]"},
  {"key": "account_type", "value": "[EDC: account_type]"},
  {"key": "response_code", "value": "[EDC: response_code]"},
  {"key": "rrn", "value": "[EDC: rrn]"},
  {"key": "buku_origin", "value": "[EDC: metadata.buku_origin]"}
]
```

### Reference Field
| FlagRight Field | EDC Source Field(s) | Notes |
|----------------|-------------------|-------|
| `reference` | `invoice_number` or `rrn` | Use RRN (Retrieval Reference Number) if available, otherwise invoice number |

## Transaction Type Mappings

| EDC Type | FlagRight Type | Description |
|----------|---------------|-------------|
| `INQUIRY` | `INQUIRY` | Balance inquiry transactions |
| `CASH_WITHDRAWAL` | `WITHDRAWAL` | ATM/cash withdrawal transactions |
| `POSTING` | `TRANSFER` | Money transfer transactions |

## Sample Transformation

### EDC Cash Withdrawal Example
```json
{
  "id": "99d14c13-1aae-4c1c-86df-fcad8cc755e8",
  "type": "CASH_WITHDRAWAL",
  "amount": "170000",
  "card_number": "627761******2695",
  "user_id": "82194687718",
  "terminal_id": "71880358",
  "merchant_id": "718530055370369",
  "created_at": "2025-12-23T04:56:27.579Z",
  "dest_acc_no": "1939715347",
  "dest_bank_code": "00000000009",
  "source_bank_code": "00000000123"
}
```

### Mapped FlagRight Request
```json
{
  "type": "WITHDRAWAL",
  "transactionId": "99d14c13-1aae-4c1c-86df-fcad8cc755e8",
  "timestamp": 1735024587579,
  "originUserId": "82194687718",
  "destinationUserId": "1939715347",
  "originAmountDetails": {
    "transactionAmount": 170000,
    "transactionCurrency": "IDR",
    "country": "ID"
  },
  "destinationAmountDetails": {
    "transactionAmount": 170000,
    "transactionCurrency": "IDR",
    "country": "ID"
  },
  "originPaymentDetails": {
    "method": "CARD",
    "card": {
      "cardNumber": "627761******2695",
      "cardType": "DEBIT"
    }
  },
  "destinationPaymentDetails": {
    "method": "BANK_ACCOUNT",
    "bankAccount": {
      "accountNumber": "1939715347",
      "routingNumber": "00000000009"
    }
  },
  "originDeviceData": {
    "deviceId": "71880358"
  },
  "tags": [
    {"key": "merchant_id", "value": "718530055370369"},
    {"key": "terminal_id", "value": "71880358"},
    {"key": "source_bank_code", "value": "00000000123"},
    {"key": "dest_bank_code", "value": "00000000009"},
    {"key": "provider", "value": "BBW_AJ"}
  ],
  "reference": "99d14c13-1aae-4c1c-86df-fcad8cc755e8"
}
```

## Implementation Notes

1. **Currency**: All EDC transactions appear to be in IDR (Indonesian Rupiah)
2. **Country**: Default to "ID" for Indonesia based on merchant location data
3. **Timestamp Conversion**: Convert ISO 8601 strings to UNIX timestamps in milliseconds
4. **Card Data**: EDC provides masked card numbers; expiry dates may need parsing from track2Data
5. **Device Information**: Rich device metadata available in EDC's metadata field
6. **Transaction Status**: EDC status (PENDING/SUCCESS/FAILED) can be included in tags
7. **Missing Fields**: Some optional FlagRight fields like IP address are not available in EDC data

## Data Quality Considerations

- **Masked Card Numbers**: EDC provides masked card numbers for security
- **Missing Timestamps**: Some EDC records may have null timestamps for failed transactions
- **Optional Fields**: Many FlagRight optional fields may be null based on EDC data availability
- **Provider Mapping**: EDC provider codes (BBW_AJ, BBW_NOBU) can be preserved in tags for traceability