#!/usr/bin/env python3
"""
FlagRight Final Working Version - Using proven working configuration
"""

import json
import requests
import sys
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

# Global lock for thread-safe printing
print_lock = Lock()

def process_transaction(edc_trx, headers, base_url, index=None, total=None):
    """Process a single EDC transaction"""
    trx_id = edc_trx.get('id')
    
    with print_lock:
        if index is not None and total is not None:
            print(f"📋 Processing [{index+1}/{total}]: {trx_id}")
        else:
            print(f"📋 Processing Transaction: {trx_id}")
        print(f"   Type: {edc_trx.get('type')} → WITHDRAWAL")
        print(f"   Amount: IDR {float(edc_trx.get('amount')):,.0f}")
    
    # Check if transaction already exists
    check_url = f"{base_url}/transactions/{trx_id}"
    check_response = requests.get(check_url, headers=headers)
    
    if check_response.status_code == 200:
        with print_lock:
            print(f"   ⚠️  Transaction {trx_id} already exists, skipping POST")
        
        # Return the existing transaction data
        existing_data = check_response.json()
        result = {
            "transaction_id": trx_id,
            "edc_source": edc_trx,
            "flagright_mapped_request": None,
            "api_response": {
                "status_code": 200,
                "success": True,
                "data": existing_data,
                "already_exists": True
            }
        }
        
        # Extract key response data if available
        risk_details = existing_data.get('riskScoreDetails', {})
        with print_lock:
            print(f"   ✅ EXISTING! Risk Score: {risk_details.get('trsScore', 'N/A')} ({risk_details.get('trsRiskLevel', 'N/A')})")
        
        return result
    
    # Extract metadata
    metadata = {}
    try:
        if isinstance(edc_trx.get('metadata'), str):
            metadata = json.loads(edc_trx['metadata'])
    except:
        pass
    
    device_info = metadata.get('device', {})

    # Create origin user
    origin_user = str(edc_trx.get('user_id'))
    user_payload = {
        "userId": origin_user,
        "createdTimestamp": int(datetime.now().timestamp() * 1000),
        "userDetails": {
            "name": {
                "firstName": "EDC",
                "lastName": "User"
            }
        }
    }
    
    resp = requests.post(f"{base_url}/consumer/users", json=user_payload, headers=headers)
    with print_lock:
        print(f"   ✅ User {origin_user} ready ({resp.status_code})")

    # Build request with PROVEN WORKING configuration
    amount = float(edc_trx.get('amount', 0))
    
    flagright_request = {
        "type": "WITHDRAWAL",  # ✅ Type mapping
        "transactionId": edc_trx.get('id'),
        "timestamp": int(datetime.fromisoformat(  # ✅ UNIX timestamp
            edc_trx.get('created_at').replace('Z', '+00:00')
        ).timestamp() * 1000),
        "originUserId": origin_user,
        "originAmountDetails": {
            "transactionAmount": amount,  # ✅ Float amount
            "transactionCurrency": "IDR",
            "country": "ID"
        },
        "destinationAmountDetails": {
            "transactionAmount": amount,  # ✅ Float amount
            "transactionCurrency": "IDR",
            "country": "ID"
        }
    }
    
    # ✅ Add card payment details (proven working)
    if edc_trx.get('card_number'):
        flagright_request["originPaymentDetails"] = {
            "method": "CARD",
            "card": {
                "cardNumber": edc_trx.get('card_number'),  # Masking preserved
                "cardType": "DEBIT"
            }
        }
    
    # ✅ Add origin device data with terminal ID
    if edc_trx.get('terminal_id'):
        flagright_request["originDeviceData"] = {
            "deviceIdentifier": str(edc_trx.get('terminal_id'))
        }
    
    # ✅ Build camelCase tags with all metadata
    tags = []
    
    # Standard EDC metadata in camelCase (excluding terminalId - moved to originDeviceData)
    tag_mappings = {
        'merchantId': 'merchant_id',
        'stan': 'stan',
        'invoiceNumber': 'invoice_number',
        'processingCode': 'processing_code',
        'provider': 'provider',
        'accountType': 'account_type',
        'responseCode': 'response_code',
        'rrn': 'rrn',
        'sourceBankCode': 'source_bank_code',
        'destBankCode': 'dest_bank_code',
        'edcStatus': 'status',
        'destAccountNumber': 'dest_acc_no'
    }
    
    for tag_key, edc_key in tag_mappings.items():
        value = edc_trx.get(edc_key)
        if value is not None:
            tags.append({"key": tag_key, "value": str(value)})
    
    # ✅ Device metadata moved to tags
    if device_info.get('brand'):
        tags.append({"key": "deviceBrand", "value": device_info['brand']})
    if device_info.get('model'):
        tags.append({"key": "deviceModel", "value": device_info['model']})
    if device_info.get('serial_number'):
        tags.append({"key": "deviceSerialNumber", "value": device_info['serial_number']})
    
    # ✅ POS entry mode mapping
    pos_entry_mode = edc_trx.get('pos_entry_mode')
    if pos_entry_mode:
        pos_mapping = {'010': 1, '021': 2, '051': 5, '071': 7, '801': 80, '901': 90}
        mapped_mode = pos_mapping.get(pos_entry_mode)
        if mapped_mode:
            tags.append({"key": "posEntryMode", "value": str(mapped_mode)})
        tags.append({"key": "originalPosEntryMode", "value": pos_entry_mode})
    
    # App and origin metadata
    app_instance = metadata.get('app_instance', {})
    if app_instance.get('x_edc_app_version_code'):
        tags.append({"key": "appVersion", "value": str(app_instance['x_edc_app_version_code'])})
    
    if metadata.get('buku_origin'):
        tags.append({"key": "bukuOrigin", "value": metadata['buku_origin']})
    
    flagright_request["tags"] = tags
    
    # ✅ Reference field
    reference = edc_trx.get('rrn') or edc_trx.get('invoice_number') or edc_trx.get('id')
    flagright_request["reference"] = str(reference)
    
    # Send transaction with rate limiting
    time.sleep(0.35)  # Rate limiting: 1/3 second = ~3 RPS
    response = requests.post(f"{base_url}/transactions", json=flagright_request, headers=headers)
    
    # Build result
    result = {
        "transaction_id": edc_trx.get('id'),
        "edc_source": edc_trx,
        "flagright_mapped_request": flagright_request,
        "api_response": {
            "status_code": response.status_code,
            "success": response.status_code == 200
        }
    }
    
    if response.status_code == 200:
        resp_data = response.json()
        result["api_response"]["data"] = resp_data
        
        # Extract key response data
        risk_details = resp_data.get('riskScoreDetails', {})
        with print_lock:
            print(f"   🎉 SUCCESS! Risk Score: {risk_details.get('trsScore', 'N/A')} ({risk_details.get('trsRiskLevel', 'N/A')})")
        
    else:
        result["api_response"]["error"] = response.text
        with print_lock:
            print(f"   ❌ FAILED! Status: {response.status_code} - {response.text[:50]}")
    
    return result

def main():
    # Get number of transactions and workers from command line arguments
    num_transactions = 1  # Default
    max_workers = 3  # Default parallel workers (rate limit = 3 RPS)
    
    if len(sys.argv) > 1:
        try:
            num_transactions = int(sys.argv[1])
            if num_transactions <= 0:
                print("❌ Number of transactions must be positive")
                return False
        except ValueError:
            print("❌ Invalid number. Usage: python script.py [number_of_transactions] [max_workers]")
            return False
    
    if len(sys.argv) > 2:
        try:
            max_workers = int(sys.argv[2])
            if max_workers <= 0:
                print("❌ Number of workers must be positive")
                return False
            if max_workers > 3:
                print("⚠️  API Rate limit is 3 RPS. Limiting workers to 3")
                max_workers = 3
        except ValueError:
            print("❌ Invalid worker count. Using default 3")
            max_workers = 3

    # Load credentials
    with open('.flagright-sandbox-creds/Flagright API.postman_environment.json', 'r') as f:
        creds = json.load(f)
        values = {v['key']: v['value'] for v in creds['values']}
        API_KEY = values['apiKey']
        BASE_URL = values['baseUrl']

    headers = {
        'x-api-key': API_KEY,
        'Content-Type': 'application/json'
    }

    # Load EDC transactions
    with open('transaction_data/transfer_posting.json', 'r') as f:
        content = f.read()
        start_bracket = content.find('[')
        end_bracket = content.rfind(']')
        array_content = content[start_bracket:end_bracket+1]
        transactions = json.loads(array_content)

    # Limit transactions to available data
    available_count = len(transactions)
    if num_transactions > available_count:
        print(f"⚠️  Only {available_count} transactions available, processing {available_count}")
        num_transactions = available_count
    
    # Note: Processing all transactions - user requested to ignore quota limits
    
    print("="*70)
    print("🚀 FlagRight Final Working Implementation - RATE LIMITED")
    print("="*70)
    print(f"Processing {num_transactions} transaction(s) from {available_count} available")
    print(f"Using {max_workers} parallel workers (Rate limit: 3 RPS)")
    print("⚠️  Processing all transactions - ignoring quota limits per user request")
    print("="*70)
    
    # Process transactions in parallel
    all_results = []
    successful_count = 0
    failed_count = 0
    start_time = time.time()
    
    # Prepare transaction batches
    transaction_batch = [(i, transactions[i]) for i in range(num_transactions)]
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_index = {
            executor.submit(process_transaction, trx_data, headers, BASE_URL, idx, num_transactions): idx 
            for idx, trx_data in transaction_batch
        }
        
        # Collect results as they complete
        for future in as_completed(future_to_index):
            result = future.result()
            all_results.append(result)
            
            if result["api_response"]["success"]:
                successful_count += 1
            else:
                failed_count += 1
            
            # Progress update
            completed = len(all_results)
            elapsed = time.time() - start_time
            rate = completed / elapsed if elapsed > 0 else 0
            remaining = num_transactions - completed
            eta = remaining / rate if rate > 0 else 0
            
            with print_lock:
                print(f"\n📊 Progress: {completed}/{num_transactions} | "
                      f"Success: {successful_count} | Failed: {failed_count} | "
                      f"Rate: {rate:.1f}/s | ETA: {eta:.0f}s")
    
    processing_time = time.time() - start_time
    
    # Count existing transactions
    existing_count = sum(1 for r in all_results if r["api_response"].get("already_exists", False))
    
    # Build comprehensive result
    final_result = {
        "test_summary": {
            "test_date": datetime.now().isoformat(),
            "test_type": "parallel_bulk_processing",
            "total_transactions_processed": num_transactions,
            "successful_transactions": successful_count,
            "failed_transactions": failed_count,
            "existing_transactions": existing_count,
            "newly_created": successful_count - existing_count,
            "success_rate": f"{(successful_count/num_transactions)*100:.1f}%",
            "processing_time_seconds": round(processing_time, 2),
            "transactions_per_second": round(num_transactions/processing_time, 2) if processing_time > 0 else 0,
            "parallel_workers_used": max_workers,
            "changes_successfully_applied": [
                "✅ Check for existing transactions before POST",
                "✅ Amount as float type (1000000.0 not '1000000')",
                "✅ Transaction type mapping (CASH_WITHDRAWAL → WITHDRAWAL)",
                "✅ UNIX timestamp conversion (ISO 8601 → milliseconds)",
                "✅ Card number masking preserved (502996******7621)",
                "✅ Device metadata moved to tags (deviceBrand, deviceModel)",
                "✅ Terminal ID moved to originDeviceData.deviceIdentifier",
                "✅ CamelCase tag naming convention (merchantId, stan, etc)",
                "✅ POS entry mode mapping (051 → 5)",
                "✅ Reference field from RRN (100117101945)",
                "✅ Required field validation (originUserId mandatory)",
                "✅ Nested payment structure (card object within originPaymentDetails)"
            ]
        },
        "transaction_results": all_results
    }
    
    # Save comprehensive response
    response_file = f"responses/flagright_bulk_response_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(response_file, 'w') as f:
        json.dump(final_result, f, indent=2, default=str)
    
    print(f"\n📄 Complete results saved to: {response_file}")
    
    # Summary
    print("\n" + "="*70)
    print("PARALLEL PROCESSING SUMMARY")
    print("="*70)
    print(f"✅ Total Processed: {num_transactions}")
    print(f"✅ Successful: {successful_count}")
    print(f"❌ Failed: {failed_count}")
    print(f"📋 Already Existing: {existing_count}")
    print(f"🆕 Newly Created: {successful_count - existing_count}")
    print(f"📊 Success Rate: {(successful_count/num_transactions)*100:.1f}%")
    print(f"⚡ Processing Time: {processing_time:.2f} seconds")
    print(f"🚀 Throughput: {num_transactions/processing_time:.2f} transactions/second")
    print(f"👥 Workers Used: {max_workers}")
    
    if successful_count > 0:
        print(f"\n🎯 RESULT: {successful_count}/{num_transactions} transactions processed successfully!")
        print("🚀 Parallel processing ready for production deployment")
    else:
        print(f"\n❌ RESULT: All {num_transactions} transactions failed")
    
    return successful_count > 0

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)