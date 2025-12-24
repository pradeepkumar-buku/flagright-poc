# FlagRight Business User Integration Guide

This guide walks you through running the FlagRight Business User Integration script with sample data.

## Prerequisites

- Python 3.7+
- `requests` library: `pip install requests`
- FlagRight API key
- Janus user data file

## Quick Start

### 1. Set up Environment

```bash
# Navigate to the project directory
cd /Users/pradeepkumar/Desktop/buku-services/flagright-documentation

# Install dependencies
pip install requests

# Set your API key (optional - can also use --api-key flag)
export FLAGRIGHT_API_KEY=your_flagright_api_key_here
```

### 2. Test with Sample Users (Count-Based Processing)

**The script automatically loads API credentials from `.flagright-sandbox-creds/Flagright API.postman_environment.json`**

```bash
# Test with 1 user (dry run) - credentials auto-loaded
python final-implementation/flagright_user_integration.py 1 --dry-run

# Test with 5 users (dry run)
python final-implementation/flagright_user_integration.py 5 --dry-run --verbose

# Process 3 users with actual API calls - credentials auto-loaded
python final-implementation/flagright_user_integration.py 3
```

### 3. Run with All Users

Once you're satisfied with the sample runs:

```bash
# Process all users - credentials auto-loaded
python final-implementation/flagright_user_integration.py
```

## Command Line Options

### Count-Based Usage (Recommended)
```bash
python final-implementation/flagright_user_integration.py [COUNT] [OPTIONS]
```

| Option | Description | Default |
|--------|-------------|---------|
| `COUNT` | Number of users to process (positional) | All users |
| `--api-key` | FlagRight API key | From `FLAGRIGHT_API_KEY` env var |
| `--users-file` | Path to Janus users JSON file | `user-data/janus_user_data.json` |
| `--base-url` | FlagRight API base URL | `https://sandbox-asia-1.api.flagright.com` |
| `--dry-run` | Test mode (no API calls) | False |
| `--max-retries` | Max API retry attempts | 3 |
| `--verbose` | Enable debug logging | False |

## Sample Usage Examples

### Example 1: Count-Based Processing (Like Original Script)
```bash
# Test with 1 user - credentials auto-loaded
python final-implementation/flagright_user_integration.py 1

# Test with 5 users (dry run) - credentials auto-loaded  
python final-implementation/flagright_user_integration.py 5 --dry-run

# Process 10 users - credentials auto-loaded
python final-implementation/flagright_user_integration.py 10
```

### Example 2: Override Credentials (if needed)
```bash
# Override API key
python final-implementation/flagright_user_integration.py 3 --api-key YOUR_CUSTOM_API_KEY

# Override base URL for production
python final-implementation/flagright_user_integration.py 5 \
    --base-url https://api.flagright.com
```

### Example 3: Environment Variable Fallback
```bash
# If credentials file missing, use env vars
export FLAGRIGHT_API_KEY=your_api_key
python final-implementation/flagright_user_integration.py 3
```

### Example 4: Verbose Testing
```bash
# Detailed logging for first user - credentials auto-loaded
python final-implementation/flagright_user_integration.py 1 \
    --dry-run \
    --verbose
```

## Expected Output

### Count-Based Processing Output (New Format)
```
======================================================================
🚀 FlagRight Business User Integration
======================================================================
Processing 3 user(s) from 100 available
======================================================================

📋 Processing User 1/3: 063d12f4-977a-471a-90d1-961fbb4d2d57
   Partner ID: 811212704
   Status: ACTIVE
   🎉 SUCCESS! User created

📋 Processing User 2/3: 8e068672-94ed-4360-9e9f-9ce78e6b0f94
   Partner ID: 811444542
   Status: ACTIVE
   🎉 SUCCESS! User created

📋 Processing User 3/3: d43e62ac-0298-4c9d-bc0e-896d33135b7c
   Partner ID: 81210734098
   Status: ACTIVE
   ⚠️ User already exists

📄 Complete results saved to: responses/flagright_business_user_response_20241224_143052.json

======================================================================
BULK BUSINESS USER PROCESSING SUMMARY
======================================================================
✅ Total Processed: 3
✅ Successful: 2
❌ Failed: 0
⚠️ Skipped: 1
📊 Success Rate: 66.7%

🎯 RESULT: 2/3 users processed successfully!
🚀 Ready for production deployment
```

### Dry Run Output
```
python final-implementation/flagright_user_integration.py 2 --dry-run

======================================================================
🚀 FlagRight Business User Integration
======================================================================
Processing 2 user(s) from 100 available
======================================================================

📋 Processing User 1/2: 063d12f4-977a-471a-90d1-961fbb4d2d57
   Partner ID: 811212704
   Status: ACTIVE
   [DRY RUN] Would create user: 063d12f4-977a-471a-90d1-961fbb4d2d57

📋 Processing User 2/2: 8e068672-94ed-4360-9e9f-9ce78e6b0f94
   Partner ID: 811444542
   Status: ACTIVE
   [DRY RUN] Would create user: 8e068672-94ed-4360-9e9f-9ce78e6b0f94

📄 Complete results saved to: responses/flagright_business_user_response_20241224_143052.json

======================================================================
BULK BUSINESS USER PROCESSING SUMMARY
======================================================================
✅ Total Processed: 2
✅ Successful: 2
❌ Failed: 0
⚠️ Skipped: 0
📊 Success Rate: 100.0%

🔍 DRY RUN MODE - No actual API calls were made

🎯 RESULT: 2/2 users processed successfully!
🚀 Ready for production deployment
```

### Actual Run Output
```
2024-12-24 10:30:00 - __main__ - INFO - ✅ User 063d12f4-977a-471a-90d1-961fbb4d2d57 created successfully
2024-12-24 10:30:01 - __main__ - INFO - ✅ User 8e068672-94ed-4360-9e9f-9ce78e6b0f94 created successfully
2024-12-24 10:30:01 - __main__ - INFO - ⚠️ User d43e62ac-0298-4c9d-bc0e-896d33135b7c already exists
...
```

## Field Mapping Overview

The script maps Janus user data to FlagRight Business User format:

### Core Mappings (Corrected)
- `partner_id` → `userId` (REQUIRED)
- `created_at` → `createdTimestamp` (converted to epoch milliseconds) (REQUIRED)
- `metadata.account_name` → `legalEntity.companyGeneralDetails.legalName` (REQUIRED)
- `metadata.account_nik` → `legalEntity.companyRegistrationDetails.registrationIdentifier` (OPTIONAL)
- `metadata.account_email` → `legalEntity.contactDetails.emailIds` (simple string array) (OPTIONAL)
- `partner_id` → `legalEntity.contactDetails.contactNumbers` (with +62 country code) (OPTIONAL)

### Status Mappings
- **KYC Status**: `VERIFIED`→`SUCCESSFUL`, `PENDING`→`IN_PROGRESS`, `INITIAL`→`NOT_STARTED`
- **User State**: `ACTIVE`→`ACTIVE`, `INACTIVE`→`DORMANT`, `SUSPENDED`→`SUSPENDED`

### Removed Fields
- ❌ **businessIndustry** - Not valid in FlagRight schema
- ❌ **riskLevel** - Auto-calculated by FlagRight, don't set manually
- ❌ **emailType/phoneType** - Contact details use simple string arrays
- ❌ **userSegment** - Not available in our source data

### Sample Transformed User (Corrected)
```json
{
  "userId": "811212704",
  "createdTimestamp": 1679958514996,
  "legalEntity": {
    "companyGeneralDetails": {
      "legalName": "DARYANI S.PD",
      "operatingCountries": ["ID"]
    },
    "companyRegistrationDetails": {
      "registrationIdentifier": "3206261911790001",
      "registrationCountry": "ID"
    },
    "contactDetails": {
      "emailIds": ["daryani1979@gmail.com"],
      "contactNumbers": ["+62811212704"]
    }
  },
  "kycStatusDetails": {"status": "SUCCESSFUL"},
  "userStateDetails": {"state": "ACTIVE"},
  "tags": [
    {"key": "tenant_id", "value": "3c58c08d-ac83-4781-b692-56b6a4118b4f"},
    {"key": "partner_id", "value": "811212704"},
    {"key": "kyc_tier", "value": "SUPREME"},
    {"key": "kyb_status", "value": "MANUALLY_VERIFIED"},
    {"key": "created_at", "value": "1679958514996", "isTimestamp": true}
  ]
}
```

## Troubleshooting

### Common Issues

1. **Missing API Key**
   ```
   ❌ API key is required. Use --api-key or set FLAGRIGHT_API_KEY environment variable
   ```
   **Solution**: Set the API key using `--api-key` flag or `FLAGRIGHT_API_KEY` environment variable.

2. **File Not Found**
   ```
   ❌ File not found: user-data/janus_user_data.json
   ```
   **Solution**: Ensure the users file exists at the specified path.

3. **API Errors**
   ```
   ❌ Failed to create user after 3 attempts: API Error 401: Unauthorized
   ```
   **Solution**: Check your API key is correct and has proper permissions.

4. **Network Issues**
   ```
   ⚠️ Network error attempt 1 for user, retrying...
   ```
   **Solution**: The script automatically retries with exponential backoff.

### Testing with Single User

To test with a single user from your dataset:

```bash
# Extract first user to test file
python3 -c "
import json
with open('user-data/janus_user_data.json', 'r') as f:
    users = json.load(f)
with open('test_user.json', 'w') as f:
    json.dump([users[0]], f, indent=2)
"

# Test with single user
python final-implementation/flagright_user_integration.py \
    --api-key YOUR_API_KEY \
    --users-file test_user.json \
    --dry-run \
    --verbose
```

## Script Features

- ✅ **Error Handling**: Automatic retry with exponential backoff
- ✅ **Logging**: Comprehensive logging with different levels
- ✅ **Dry Run**: Test transformations without API calls
- ✅ **Environment Variables**: Support for configuration via env vars
- ✅ **Progress Tracking**: Shows progress through user list
- ✅ **Summary Report**: Detailed statistics at the end
- ✅ **Duplicate Detection**: Handles already existing users gracefully
- ✅ **Field Validation**: Safe parsing of JSON metadata
- ✅ **Timestamp Conversion**: Proper ISO to epoch conversion

## Next Steps

1. Start with dry run to validate transformations
2. Test with a small subset of users
3. Review the output and summary
4. Run full dataset when satisfied
5. Monitor the logs for any issues
6. Check FlagRight dashboard to verify user creation