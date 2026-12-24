# Release Process

Harbor ships to production continuously. This page describes how a change moves from a pull request to customers.

## Pull requests

Every change needs a pull request with at least one approving review from a code owner. The continuous integration pipeline must pass, including unit tests, type checks and a migration dry run against a copy of the production schema.

## Staging

Merged changes deploy to staging automatically. Staging runs synthetic checks every 5 minutes that log in, run a query and trigger a sync. A change may only be promoted to production after it has been on staging for at least 30 minutes with no failing checks.

## Canary releases

Production deploys start as a canary that serves 5 percent of traffic. The canary is compared with the rest of the fleet on error rate and p95 latency for 20 minutes. If the canary error rate is more than double the baseline, the deploy is rolled back automatically.

## Freeze windows

There is a deploy freeze from the last Friday before a major holiday until the following Tuesday. During a freeze only fixes for SEV1 or SEV2 incidents may be deployed, and each one needs approval from an engineering director.

## Database migrations

Migrations must be backward compatible with the previous release so that a rollback never needs a schema change. Columns are removed in two steps: the code stops reading the column in one release, and the column is dropped in a later release.

## Release notes

Customer-facing changes are listed in the changelog every Thursday. Breaking API changes must be announced at least 90 days in advance in the changelog and by email to workspace admins.
