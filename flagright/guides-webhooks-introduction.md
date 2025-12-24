# Introduction to Flagright Webhooks

A webhook enables Flagright to push real-time notifications to your app using HTTPS with JSON payloads.

## When Webhooks Are Useful

Webhooks are particularly valuable for notifications about:

* Transaction investigations and approvals
* User state changes
* New case or alert creation
* Case or alert closure
* Rule action updates

## Webhook Implementation Steps

1. Identify events to monitor
2. Create a webhook endpoint on your server
3. Handle requests by parsing event objects
4. Deploy endpoint as publicly accessible HTTPS URL
5. Register URL in Flagright console and securely store signing key

## Event Payload Structure

| Property | Description |
| -------- | ----------- |
| id | Unique event identifier |
| type | Event type (e.g., USER_STATE_UPDATED) |
| data | Event-associated data object |
| createdTimestamp | Event creation time (Unix epoch milliseconds) |

## Sample Event Payload

```json
{
  "id": "2fa554d3-1ffa-4361-9af6-5479c2d4847f",
  "type": "USER_STATE_UPDATED",
  "createdTimestamp": 1661522222301,
  "triggeredBy": "MANUAL",
  "data": {
    "userId": "U-1",
    "state": "BLOCKED",
    "reason": "updated manually"
  }
}
```