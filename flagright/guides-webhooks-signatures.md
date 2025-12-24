# Signatures

Flagright signs webhook events with a signature in the `X-Flagright-Signature` header to verify event authenticity. 

## Key Points

- Retrieve endpoint secret from Console's Webhooks settings
- Each endpoint has a unique secret key
- Signatures use HMAC with SHA-256 hash function

## Signature Verification Process

### Prerequisites
- Obtain endpoint-specific secret key
- Access webhook event's request body
- Extract `X-Flagright-Signature` header

### Verification Steps
1. Compute HMAC using:
   - Endpoint's signing secret as key
   - Request body as message
2. Compare computed signature with received signatures

### Code Example (TypeScript)

```typescript
const hmac = createHmac('sha256', 'your-webhook-secret-key')
hmac.update(request.body)
const receivedSignatures = request.headers['X-Flagright-Signature'].split(',')
const calculatedSignature = hmac.digest('hex')

if (!receivedSignatures.includes(calculatedSignature)) {
  throw new Error('Invalid signature')
}
```

### Additional Notes
- Multiple signatures possible during secret rotation
- Each signature represents a different active secret key