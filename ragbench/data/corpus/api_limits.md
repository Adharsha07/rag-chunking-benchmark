# API Rate Limits

The Harbor REST API lets you run queries, manage datasets and trigger syncs from your own code. To keep the service fast for everyone, requests are rate limited per API key.

## Request limits

Each API key may send 600 requests per minute. Bursts are allowed up to 100 requests in any single second as long as the per-minute total stays under the limit. Query endpoints have an extra limit of 20 concurrent running queries per workspace.

## When you hit a limit

Requests over the limit receive HTTP status 429 with a Retry-After header. The header gives the number of seconds to wait before retrying. Clients should back off exponentially and add random jitter so that many workers do not retry at the same moment.

## Pagination

List endpoints return at most 1,000 items per page. The response includes a next_cursor value, and you pass it as the cursor parameter to fetch the following page. Cursors expire after 24 hours, so long exports should be completed within a day.

## API keys

API keys are created under Settings, then Developer. A key inherits the permissions of the user who created it, so a key made by a viewer cannot write data. Keys can be given an expiry date, and keys that have not been used for 180 days are disabled automatically.

## Webhooks

Webhooks notify your service when a sync finishes or fails. Each delivery is signed with an HMAC-SHA256 signature in the X-Harbor-Signature header, and receivers should reject payloads whose signature does not match. Failed deliveries are retried up to 8 times over roughly 12 hours.

## Versioning

The API is versioned in the URL path. Version v2 is current. Version v1 will stop accepting requests on 30 June 2027, and responses from v1 include a Sunset header with that date.
