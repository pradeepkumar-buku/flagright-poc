# Subscribe to Flagright Webhooks

## Webhook Subscription Steps

### Step 1: Identify Events
- Browse the list of events you want to subscribe to
- Multiple events can be subscribed to a single webhook endpoint

### Step 2: Create Webhook Endpoint
- Set up an HTTP endpoint
- Accept unauthenticated POST requests

### Step 3: Handle Flagright Requests
- Configure endpoint to read event objects
- Event structure includes:
  - `id`
  - `type`
  - `createdTimestamp`
  - `data`

#### Key Requirements
- Return a 2xx response quickly
- Flagright has built-in retry mechanisms
- Retries continue for up to 3 days
- Stops if no 2xx response received

### Step 4: Secure Webhooks (Recommended)
- Use webhook signatures for verification
- Limit endpoint access to specific IP addresses

#### Python Flask Example
```python
@app.route('/flagright_webhooks', methods=['POST'])
def webhook():
    event = request.json
    if event.type == 'USER_STATE_UPDATED':
        latest_user_state = event.data
        # Handle user state
    else:
        print(f'Unhandled event type ${event.type}')
    return 'OK'
```

### IP Allowlist
Separate IP lists provided for Sandbox and Production environments across multiple global regions.