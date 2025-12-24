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
    
    RISK_LEVEL_MAPPING = {
        'SUPREME': 'LOW',
        'ADVANCED': 'MEDIUM',
        'NON_KYC': 'VERY_HIGH'
    }
    
    USER_SEGMENT_MAPPING = {
        'SUPREME': 'ENTERPRISE',
        'ADVANCED': 'SME',
        'NON_KYC': 'STARTUP'
    }

    @staticmethod
    def convert_iso_to_epoch_ms(iso_timestamp: str) -> int:
        """Convert ISO 8601 timestamp to epoch milliseconds"""
        try:
            dt = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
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
                "businessIndustry": ["FINANCIAL_SERVICES"],
                "operatingCountries": ["ID"]
            }
        }

        # Legal name from account_name or fallback to partner_id
        account_name = metadata.get('account_name')
        if account_name:
            legal_entity["companyGeneralDetails"]["legalName"] = account_name
        else:
            partner_id = user_data.get('partner_id', 'Unknown')
            legal_entity["companyGeneralDetails"]["legalName"] = f"Business User {partner_id}"

        # User segment based on KYC tier
        kyc_tier = metadata.get('kyc_tier')
        if kyc_tier in self.USER_SEGMENT_MAPPING:
            legal_entity["companyGeneralDetails"]["userSegment"] = self.USER_SEGMENT_MAPPING[kyc_tier]

        # Company registration details
        account_nik = metadata.get('account_nik')
        if account_nik:
            legal_entity["companyRegistrationDetails"] = {
                "registrationIdentifier": account_nik,
                "countryOfRegistration": "ID"
            }

        # Contact details
        contact_details = {}
        
        # Email
        account_email = metadata.get('account_email')
        if account_email:
            contact_details["emailIds"] = [{
                "emailId": account_email,
                "emailType": "BUSINESS"
            }]

        # Phone number from partner_id
        partner_id = user_data.get('partner_id')
        if partner_id:
            contact_details["phoneNumbers"] = [{
                "phoneNumber": partner_id,
                "phoneType": "BUSINESS"
            }]

        if contact_details:
            legal_entity["contactDetails"] = contact_details

        return legal_entity

    def build_kyc_status_details(self, metadata: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Build KYC status details if available"""
        kyc_status = metadata.get('kyc_status')
        if kyc_status and kyc_status in self.KYC_STATUS_MAPPING:
            return {
                "status": self.KYC_STATUS_MAPPING[kyc_status]
            }
        return None

    def build_user_state_details(self, user_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Build user state details"""
        status = user_data.get('status')
        if status and status in self.USER_STATE_MAPPING:
            return {
                "state": self.USER_STATE_MAPPING[status]
            }
        return None

    def get_risk_level(self, metadata: Dict[str, Any]) -> Optional[str]:
        """Get risk level based on KYC tier"""
        kyc_tier = metadata.get('kyc_tier')
        return self.RISK_LEVEL_MAPPING.get(kyc_tier)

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

        # Build tags list
        for key, value in tag_mappings.items():
            if value is not None:
                tag_entry = {"key": key, "value": str(value)}
                tags.append(tag_entry)

        # Add timestamp tags with isTimestamp flag
        timestamp_fields = {
            'created_at': user_data.get('created_at'),
            'updated_at': user_data.get('updated_at'),
            'kyc_registration_date': metadata.get('kyc_registration_date'),
            'completed_date': metadata.get('completed_date'),
            'modified_date': metadata.get('modified_date')
        }

        for key, value in timestamp_fields.items():
            if value:
                tag_entry = {
                    "key": key,
                    "value": str(value),
                    "isTimestamp": True
                }
                tags.append(tag_entry)

        return tags

    def transform_to_flagright_format(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Janus user data to FlagRight Business User format"""
        metadata = self.parse_metadata(user_data.get('metadata', '{}'))

        # Build base payload using account_id as userId (per requirement)
        flagright_payload = {
            "userId": user_data.get('account_id'),  # account_id -> userId mapping
            "createdTimestamp": self.convert_iso_to_epoch_ms(user_data.get('created_at')),
            "legalEntity": self.build_legal_entity(user_data, metadata),
            "tags": self.build_tags(user_data, metadata)
        }

        # Add optional fields if data is available
        kyc_status_details = self.build_kyc_status_details(metadata)
        if kyc_status_details:
            flagright_payload["kycStatusDetails"] = kyc_status_details

        user_state_details = self.build_user_state_details(user_data)
        if user_state_details:
            flagright_payload["userStateDetails"] = user_state_details

        risk_level = self.get_risk_level(metadata)
        if risk_level:
            flagright_payload["riskLevel"] = risk_level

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
            'X-API-KEY': api_key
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
        'users_file': os.getenv('JANUS_USERS_FILE', 'user-data/janus_user_data.json')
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
    parser = argparse.ArgumentParser(
        description='Sync Janus users to FlagRight Business Users API',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with API key
  python flagright_user_integration.py --api-key YOUR_API_KEY
  
  # Dry run mode
  python flagright_user_integration.py --api-key YOUR_API_KEY --dry-run
  
  # Custom users file
  python flagright_user_integration.py --api-key YOUR_API_KEY --users-file custom_users.json
  
  # Use environment variables
  export FLAGRIGHT_API_KEY=your_api_key
  python flagright_user_integration.py
        """
    )
    
    parser.add_argument('--api-key', 
                       help='FlagRight API key (can also use FLAGRIGHT_API_KEY env var)')
    parser.add_argument('--users-file', 
                       help='Path to Janus users JSON file (default: user-data/janus_user_data.json)')
    parser.add_argument('--base-url',
                       help='FlagRight API base URL (default: sandbox)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Run in dry-run mode (no actual API calls)')
    parser.add_argument('--max-retries', type=int, default=3,
                       help='Maximum number of API retry attempts (default: 3)')
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose logging')

    args = parser.parse_args()

    # Configure logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load configuration
    config = load_config()
    
    # Override config with CLI arguments
    api_key = args.api_key or config['api_key']
    base_url = args.base_url or config['base_url']
    users_file = args.users_file or config['users_file']

    if not api_key:
        logger.error("❌ API key is required. Use --api-key or set FLAGRIGHT_API_KEY environment variable")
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
    stats.total = len(users)

    # Process each user
    for i, user in enumerate(users, 1):
        user_id = user.get('account_id', f'user_{i}')
        logger.info(f"📋 Processing user {i}/{stats.total}: {user_id}")
        
        try:
            # Transform user data
            flagright_payload = mapper.transform_to_flagright_format(user)
            
            # Log sample transformation for first user or when verbose
            if i == 1 or args.verbose:
                logger.debug(f"📝 Transformed payload: {json.dumps(flagright_payload, indent=2)}")

            # Create user via API
            result = api_client.create_business_user(flagright_payload)
            
            if result['status'] == 'success':
                stats.increment_success()
            elif result['status'] == 'already_exists':
                stats.increment_skipped()
            else:
                stats.increment_failed()

        except Exception as e:
            logger.error(f"❌ Unexpected error processing user {user_id}: {str(e)}")
            stats.increment_failed()

    # Generate summary report
    generate_summary_report(stats, args.dry_run)


if __name__ == "__main__":
    main()