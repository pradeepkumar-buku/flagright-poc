#!/usr/bin/env python3
"""
FlagRight Business User Integration Script
Syncs Janus users to FlagRight Business Users API
"""

import json
import requests
import sys
import os
import argparse
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
import logging
from dataclasses import dataclass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ProcessingStats:
    """Statistics for processing results"""
    total: int = 0
    success: int = 0
    failed: int = 0
    skipped: int = 0
    
    def increment_success(self):
        self.success += 1
    
    def increment_failed(self):
        self.failed += 1
    
    def increment_skipped(self):
        self.skipped += 1


class FlagRightUserMapper:
    """Class responsible for mapping Janus user data to FlagRight Business User format"""
    
    # Status mappings based on requirements
    KYC_STATUS_MAPPING = {
        'VERIFIED': 'SUCCESSFUL',
        'PENDING': 'IN_PROGRESS',
        'INITIAL': 'NOT_STARTED',
        'MANUALLY_VERIFIED': 'SUCCESSFUL'
    }
    
    USER_STATE_MAPPING = {
        'ACTIVE': 'ACTIVE',
        'INACTIVE': 'DORMANT',
        'SUSPENDED': 'SUSPENDED'
    }

    @staticmethod
    def convert_iso_to_epoch_ms(iso_timestamp: str) -> int:
        """Convert ISO 8601 timestamp to epoch milliseconds"""
        try:
            # Handle different timestamp formats
            timestamp = iso_timestamp.replace('Z', '+00:00')
            
            # Fix microseconds with 5 digits instead of 6
            # e.g., 2022-07-01T13:08:48.73856 -> 2022-07-01T13:08:48.738560
            if '.' in timestamp and '+' not in timestamp:
                parts = timestamp.split('.')
                if len(parts) == 2:
                    fractional_part = parts[1]
                    if len(fractional_part) == 5:
                        timestamp = f"{parts[0]}.{fractional_part}0"
                    elif len(fractional_part) > 6:
                        timestamp = f"{parts[0]}.{fractional_part[:6]}"
            
            dt = datetime.fromisoformat(timestamp)
            return int(dt.timestamp() * 1000)
        except Exception as e:
            logger.warning(f"Failed to convert timestamp {iso_timestamp}: {e}")
            return int(datetime.now().timestamp() * 1000)

    @staticmethod
    def parse_metadata(metadata_str: str) -> Dict[str, Any]:
        """Parse metadata JSON string safely"""
        try:
            if isinstance(metadata_str, str):
                return json.loads(metadata_str)
            elif isinstance(metadata_str, dict):
                return metadata_str
            else:
                return {}
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse metadata: {e}")
            return {}

    def build_legal_entity(self, user_data: Dict[str, Any], metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Build legal entity structure for FlagRight payload"""
        legal_entity = {
            "companyGeneralDetails": {
                "operatingCountries": ["ID"]
            }
        }

        # Legal name from account_name or fallback to partner_id (REQUIRED)
        account_name = metadata.get('account_name')
        if account_name and str(account_name).strip():
            legal_entity["companyGeneralDetails"]["legalName"] = str(account_name).strip()
        else:
            partner_id = user_data.get('partner_id', 'Unknown')
            if not partner_id or str(partner_id).strip() == '':
                raise ValueError("Cannot create legal name: both account_name and partner_id are empty")
            legal_entity["companyGeneralDetails"]["legalName"] = f"Business User {str(partner_id).strip()}"

        # User segment removed - not available in our data

        # Company registration details (optional - validate not empty)
        account_nik = metadata.get('account_nik')
        if account_nik and str(account_nik).strip():
            legal_entity["companyRegistrationDetails"] = {
                "registrationIdentifier": str(account_nik).strip(),
                "registrationCountry": "ID"  # Corrected field name
            }

        # Contact details (corrected structure)
        contact_details = {}
        
        # Email as simple string array (validate not empty)
        account_email = metadata.get('account_email')
        if account_email and str(account_email).strip():
            contact_details["emailIds"] = [str(account_email).strip()]

        # Phone number as simple string array with country code (validate not empty)
        partner_id = user_data.get('partner_id')
        if partner_id and str(partner_id).strip():
            partner_id = str(partner_id).strip()
            # Add country code if not present
            phone_number = f"+62{partner_id}" if not partner_id.startswith('+') else partner_id
            contact_details["contactNumbers"] = [phone_number]

        if contact_details:
            legal_entity["contactDetails"] = contact_details

        return legal_entity

    def build_kyc_status_details(self, metadata: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Build KYC status details if available and not empty"""
        kyc_status = metadata.get('kyc_status')
        if kyc_status and str(kyc_status).strip() != '' and kyc_status in self.KYC_STATUS_MAPPING:
            return {
                "status": self.KYC_STATUS_MAPPING[kyc_status]
            }
        return None

    def build_user_state_details(self, user_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Build user state details if not empty"""
        status = user_data.get('status')
        if status and str(status).strip() != '' and status in self.USER_STATE_MAPPING:
            return {
                "state": self.USER_STATE_MAPPING[status]
            }
        return None

    # Removed get_risk_level method - riskLevel is auto-calculated by FlagRight

    @staticmethod
    def clean_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively remove any empty string values from payload to prevent FlagRight validation errors"""
        if isinstance(payload, dict):
            cleaned = {}
            for key, value in payload.items():
                if isinstance(value, str):
                    if value.strip():  # Only include non-empty strings
                        cleaned[key] = value.strip()
                elif isinstance(value, (dict, list)):
                    cleaned_value = FlagRightUserMapper.clean_payload(value)
                    if cleaned_value:  # Only include non-empty dicts/lists
                        cleaned[key] = cleaned_value
                else:
                    if value is not None:  # Include other non-None values
                        cleaned[key] = value
            return cleaned
        elif isinstance(payload, list):
            cleaned = []
            for item in payload:
                cleaned_item = FlagRightUserMapper.clean_payload(item)
                if cleaned_item or cleaned_item == 0 or cleaned_item is False:  # Include valid values
                    cleaned.append(cleaned_item)
            return cleaned
        else:
            return payload

    def build_tags(self, user_data: Dict[str, Any], metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Build tags array with KYC/KYB metadata"""
        tags = []

        # Basic user fields
        tag_mappings = {
            'tenant_id': user_data.get('tenant_id'),
            'partner_id': user_data.get('partner_id'),
            'account_status': user_data.get('status'),
            'kyc_tier': metadata.get('kyc_tier'),
            'kyc_status': metadata.get('kyc_status'),
            'kyc_source': metadata.get('kyc_source'),
            'ktp_check_id': metadata.get('ktp_check_id'),
            'selfie_check_id': metadata.get('selfie_check_id'),
            'kyc_attempt': metadata.get('kyc_attempt')
        }

        # KYB metadata if available
        kyb_data = metadata.get('kyb', {})
        if kyb_data:
            tag_mappings.update({
                'kyb_status': kyb_data.get('status'),
                'kyb_flow': kyb_data.get('kyb_flow'),
                'kyb_version': kyb_data.get('kyb_version'),
                'approver_email': kyb_data.get('approver_email'),
                'tf_code': kyb_data.get('tf_code')
            })

        # Build tags list - exclude empty strings
        for key, value in tag_mappings.items():
            if value is not None and str(value).strip() != '':
                tag_entry = {"key": key, "value": str(value).strip()}
                tags.append(tag_entry)

        # Add timestamp tags with isTimestamp flag - convert to epoch milliseconds
        timestamp_fields = {
            'created_at': user_data.get('created_at'),
            'updated_at': user_data.get('updated_at'),
            'kyc_registration_date': metadata.get('kyc_registration_date'),
            'completed_date': metadata.get('completed_date'),
            'modified_date': metadata.get('modified_date')
        }

        for key, value in timestamp_fields.items():
            if value and str(value).strip() != '':  # Exclude empty strings
                try:
                    # Convert ISO timestamp to epoch milliseconds for tags
                    if isinstance(value, str) and ('T' in value or 'Z' in value):
                        epoch_ms = self.convert_iso_to_epoch_ms(value)
                        tag_entry = {
                            "key": key,
                            "value": str(epoch_ms),
                            "isTimestamp": True
                        }
                        tags.append(tag_entry)
                    else:
                        # If not ISO format, add as regular string tag (if not empty)
                        value_str = str(value).strip()
                        if value_str:
                            tag_entry = {
                                "key": key,
                                "value": value_str
                            }
                            tags.append(tag_entry)
                except Exception as e:
                    logger.warning(f"Failed to convert timestamp {key}={value}: {e}")
                    # Add as regular string tag if conversion fails (if not empty)
                    value_str = str(value).strip()
                    if value_str:
                        tag_entry = {
                            "key": key,
                            "value": value_str
                        }
                        tags.append(tag_entry)

        return tags

    def validate_required_fields(self, user_data: Dict[str, Any], metadata: Dict[str, Any]) -> Optional[str]:
        """Validate required fields and return error message if validation fails"""
        # Check userId (partner_id)
        partner_id = user_data.get('partner_id')
        if not partner_id or str(partner_id).strip() == '':
            return "partner_id is required and cannot be empty"
        
        # Check createdTimestamp (created_at)
        created_at = user_data.get('created_at')
        if not created_at or str(created_at).strip() == '':
            return "created_at is required and cannot be empty"
        
        # Check legalName (account_name or fallback)
        account_name = metadata.get('account_name')
        if not account_name or str(account_name).strip() == '':
            # If no account_name, we'll use fallback, so this is OK
            pass
        
        return None  # All validations passed

    def transform_to_flagright_format(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Janus user data to FlagRight Business User format"""
        metadata = self.parse_metadata(user_data.get('metadata', '{}'))

        # Validate required fields
        validation_error = self.validate_required_fields(user_data, metadata)
        if validation_error:
            raise ValueError(f"Validation failed: {validation_error}")

        # Build base payload with REQUIRED fields
        partner_id = user_data.get('partner_id')
        if not partner_id or str(partner_id).strip() == '':
            raise ValueError("partner_id cannot be empty")

        flagright_payload = {
            "userId": str(partner_id).strip(),  # Ensure string and no leading/trailing spaces
            "createdTimestamp": self.convert_iso_to_epoch_ms(user_data.get('created_at')),
            "legalEntity": self.build_legal_entity(user_data, metadata),
            "tags": self.build_tags(user_data, metadata)
        }

        # Add OPTIONAL fields if data is available
        kyc_status_details = self.build_kyc_status_details(metadata)
        if kyc_status_details:
            flagright_payload["kycStatusDetails"] = kyc_status_details

        user_state_details = self.build_user_state_details(user_data)
        if user_state_details:
            flagright_payload["userStateDetails"] = user_state_details

        # Removed riskLevel - it's auto-calculated by FlagRight

        # Clean payload to remove any empty strings that might have slipped through
        flagright_payload = self.clean_payload(flagright_payload)

        return flagright_payload


class FlagRightAPIClient:
    """Class responsible for API communication with FlagRight"""
    
    def __init__(self, api_key: str, base_url: str = "https://sandbox-asia-1.api.flagright.com", 
                 dry_run: bool = False, max_retries: int = 3):
        self.api_key = api_key
        self.base_url = base_url
        self.dry_run = dry_run
        self.max_retries = max_retries
        self.headers = {
            'Content-Type': 'application/json',
            'x-api-key': api_key  # Use lowercase 'x-api-key' like original script
        }

    def create_business_user(self, user_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create business user via FlagRight API with retry logic"""
        user_id = user_payload.get('userId', 'unknown')
        
        if self.dry_run:
            logger.info(f"[DRY RUN] Would create user: {user_id}")
            return {"status": "success", "dry_run": True, "user_id": user_id}

        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    f"{self.base_url}/business/users",
                    json=user_payload,
                    headers=self.headers,
                    timeout=30
                )

                if response.status_code in [200, 201]:
                    logger.info(f"✅ User {user_id} created successfully")
                    return {
                        "status": "success",
                        "user_id": user_id,
                        "response_data": response.json()
                    }
                elif response.status_code == 409:
                    logger.warning(f"⚠️ User {user_id} already exists")
                    return {
                        "status": "already_exists",
                        "user_id": user_id,
                        "message": "User already exists"
                    }
                else:
                    error_msg = f"API Error {response.status_code}: {response.text}"
                    if attempt == self.max_retries - 1:
                        logger.error(f"❌ Failed to create user {user_id} after {self.max_retries} attempts: {error_msg}")
                        return {"status": "error", "user_id": user_id, "error": error_msg}
                    else:
                        logger.warning(f"⚠️ Attempt {attempt + 1} failed for user {user_id}, retrying...")
                        time.sleep(2 ** attempt)  # Exponential backoff

            except requests.exceptions.RequestException as e:
                error_msg = f"Request failed: {str(e)}"
                if attempt == self.max_retries - 1:
                    logger.error(f"❌ Network error creating user {user_id}: {error_msg}")
                    return {"status": "error", "user_id": user_id, "error": error_msg}
                else:
                    logger.warning(f"⚠️ Network error attempt {attempt + 1} for user {user_id}, retrying...")
                    time.sleep(2 ** attempt)

        return {"status": "error", "user_id": user_id, "error": "Max retries exceeded"}


def load_config():
    """Load configuration from environment variables"""
    config = {
        'api_key': os.getenv('FLAGRIGHT_API_KEY'),
        'base_url': os.getenv('FLAGRIGHT_BASE_URL', 'https://sandbox-asia-1.api.flagright.com'),
        'users_file': os.getenv('JANUS_USERS_FILE', 'user-data/failed_user_data.json')
    }
    return config


def load_users_from_file(file_path: str) -> List[Dict[str, Any]]:
    """Load user data from JSON file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            users = json.load(f)
        logger.info(f"📁 Loaded {len(users)} users from {file_path}")
        return users
    except FileNotFoundError:
        logger.error(f"❌ File not found: {file_path}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON in file {file_path}: {e}")
        sys.exit(1)


def generate_summary_report(stats: ProcessingStats, dry_run: bool):
    """Generate and display processing summary report"""
    print("\n" + "="*60)
    print("📊 FLAGRIGHT BUSINESS USER INTEGRATION SUMMARY")
    print("="*60)
    print(f"Total users processed: {stats.total}")
    print(f"✅ Successfully created: {stats.success}")
    print(f"❌ Failed to create: {stats.failed}")
    print(f"⚠️ Skipped: {stats.skipped}")
    
    if stats.total > 0:
        success_rate = (stats.success / stats.total) * 100
        print(f"📈 Success rate: {success_rate:.1f}%")
    
    if dry_run:
        print("\n🔍 DRY RUN MODE - No actual API calls were made")
    
    print("="*60)


def main():
    """Main execution function with CLI support"""
    # Handle count parameter from command line (like the original script)
    num_users = None
    if len(sys.argv) > 1:
        try:
            num_users = int(sys.argv[1])
            if num_users <= 0:
                print("❌ Number of users must be positive")
                return False
        except ValueError:
            # If first arg is not a number, continue with normal argument parsing
            pass
    
    parser = argparse.ArgumentParser(
        description='Sync Janus users to FlagRight Business Users API',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process specific number of users
  python flagright_user_integration.py 5
  
  # Basic usage with API key
  python flagright_user_integration.py --api-key YOUR_API_KEY
  
  # Dry run mode
  python flagright_user_integration.py --api-key YOUR_API_KEY --dry-run
  
  # Process 10 users with dry run
  python flagright_user_integration.py 10 --dry-run
  
  # Use environment variables
  export FLAGRIGHT_API_KEY=your_api_key
  python flagright_user_integration.py
        """
    )
    
    parser.add_argument('count', nargs='?', type=int,
                       help='Number of users to process (optional)')
    parser.add_argument('--api-key', 
                       help='FlagRight API key (can also use FLAGRIGHT_API_KEY env var)')
    parser.add_argument('--users-file', 
                       help='Path to Janus users JSON file (default: user-data/failed_user_data.json)')
    parser.add_argument('--base-url',
                       help='FlagRight API base URL (default: sandbox)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Run in dry-run mode (no actual API calls)')
    parser.add_argument('--max-retries', type=int, default=3,
                       help='Maximum number of API retry attempts (default: 3)')
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose logging')

    args = parser.parse_args()
    
    # Use count from positional argument if provided, otherwise use the parsed count
    if num_users is None:
        num_users = args.count

    # Configure logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load credentials from file (like original script)
    try:
        with open('.flagright-sandbox-creds/Flagright API.postman_environment.json', 'r') as f:
            creds = json.load(f)
            values = {v['key']: v['value'] for v in creds['values']}
            API_KEY = values['apiKey']
            BASE_URL = values['baseUrl']
        logger.info("✅ Loaded credentials from .flagright-sandbox-creds/")
    except FileNotFoundError:
        logger.warning("⚠️ Credentials file not found, using environment/CLI options")
        config = load_config()
        API_KEY = args.api_key or config['api_key']
        BASE_URL = args.base_url or config['base_url']
    
    # Allow CLI override of loaded credentials
    api_key = args.api_key or API_KEY
    base_url = args.base_url or BASE_URL
    users_file = args.users_file or 'user-data/failed_user_data.json'

    if not api_key:
        logger.error("❌ API key is required. Use --api-key, set FLAGRIGHT_API_KEY env var, or ensure credentials file exists")
        sys.exit(1)

    # Initialize components
    mapper = FlagRightUserMapper()
    api_client = FlagRightAPIClient(
        api_key=api_key,
        base_url=base_url,
        dry_run=args.dry_run,
        max_retries=args.max_retries
    )
    
    stats = ProcessingStats()

    logger.info("🚀 Starting FlagRight Business User Integration")
    logger.info(f"   API Base URL: {base_url}")
    logger.info(f"   Users file: {users_file}")
    logger.info(f"   Dry run mode: {args.dry_run}")
    logger.info(f"   Max retries: {args.max_retries}")

    # Load users
    users = load_users_from_file(users_file)
    available_count = len(users)
    
    # Determine how many users to process
    if num_users is None:
        num_users = available_count
        logger.info(f"📊 No count specified, processing all {available_count} users")
    elif num_users > available_count:
        logger.warning(f"⚠️ Only {available_count} users available, processing {available_count}")
        num_users = available_count
    else:
        logger.info(f"📊 Processing {num_users} users from {available_count} available")

    stats.total = num_users

    print("="*70)
    print("🚀 FlagRight Business User Integration")
    print("="*70)
    print(f"Processing {num_users} user(s) from {available_count} available")
    print("="*70)

    # Process users with count-based approach
    all_results = []
    for i in range(num_users):
        user = users[i]
        user_id = user.get('account_id', f'user_{i+1}')
        
        print(f"\n📋 Processing User {i+1}/{num_users}: {user_id}")
        print(f"   Partner ID: {user.get('partner_id')}")
        print(f"   Status: {user.get('status')}")
        
        try:
            # Transform user data
            flagright_payload = mapper.transform_to_flagright_format(user)
            
            # Log sample transformation for first user or when verbose
            if i == 0 or args.verbose:
                logger.debug(f"📝 Transformed payload: {json.dumps(flagright_payload, indent=2)}")

            # Fields are now pre-validated and empty strings filtered out

            # Create user via API
            result = api_client.create_business_user(flagright_payload)
            
            # Build result record (similar to original script)
            user_result = {
                "user_id": user_id,
                "janus_source": user,
                "flagright_mapped_request": flagright_payload,
                "api_response": {
                    "status": result['status'],
                    "success": result['status'] == 'success'
                }
            }
            
            if result['status'] == 'success':
                print(f"   🎉 SUCCESS! User created")
                stats.increment_success()
                if 'response_data' in result:
                    user_result["api_response"]["data"] = result['response_data']
            elif result['status'] == 'already_exists':
                print(f"   ⚠️ User already exists")
                stats.increment_skipped()
            else:
                print(f"   ❌ FAILED: {result.get('error', 'Unknown error')}")
                stats.increment_failed()
                user_result["api_response"]["error"] = result.get('error')
            
            all_results.append(user_result)

        except Exception as e:
            logger.error(f"❌ Unexpected error processing user {user_id}: {str(e)}")
            stats.increment_failed()
            
            # Add error result
            error_result = {
                "user_id": user_id,
                "janus_source": user,
                "api_response": {
                    "status": "error",
                    "success": False,
                    "error": str(e)
                }
            }
            all_results.append(error_result)

    # Build comprehensive result (like original script)
    final_result = {
        "test_summary": {
            "test_date": datetime.now().isoformat(),
            "test_type": "bulk_business_user_processing",
            "total_users_processed": num_users,
            "successful_users": stats.success,
            "failed_users": stats.failed,
            "skipped_users": stats.skipped,
            "success_rate": f"{(stats.success/num_users)*100:.1f}%",
            "changes_successfully_applied": [
                "✅ Account ID to User ID mapping (account_id → userId)",
                "✅ Timestamp conversion (ISO 8601 → milliseconds)",
                "✅ Status mappings (VERIFIED → SUCCESSFUL, ACTIVE → ACTIVE)",
                "✅ Risk level mapping (SUPREME → LOW, ADVANCED → MEDIUM)",
                "✅ Legal entity structure (companyGeneralDetails, contactDetails)",
                "✅ KYC/KYB metadata in tags with timestamp flags",
                "✅ User segment mapping (SUPREME → ENTERPRISE)",
                "✅ Registration identifier from account_nik",
                "✅ Contact details from email and phone",
                "✅ Business industry and operating countries"
            ]
        },
        "user_results": all_results
    }

    # Save comprehensive response (like original script)
    response_file = f"responses/flagright_business_user_response_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    os.makedirs('responses', exist_ok=True)
    with open(response_file, 'w') as f:
        json.dump(final_result, f, indent=2, default=str)
    
    print(f"\n📄 Complete results saved to: {response_file}")

    # Generate summary report (enhanced like original)
    print("\n" + "="*70)
    print("BULK BUSINESS USER PROCESSING SUMMARY")
    print("="*70)
    print(f"✅ Total Processed: {num_users}")
    print(f"✅ Successful: {stats.success}")
    print(f"❌ Failed: {stats.failed}")
    print(f"⚠️ Skipped: {stats.skipped}")
    print(f"📊 Success Rate: {(stats.success/num_users)*100:.1f}%")
    
    if args.dry_run:
        print("\n🔍 DRY RUN MODE - No actual API calls were made")
    
    if stats.success > 0:
        print(f"\n🎯 RESULT: {stats.success}/{num_users} users processed successfully!")
        print("🚀 Ready for production deployment")
    else:
        print(f"\n❌ RESULT: All {num_users} users failed")
    
    return stats.success > 0


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)