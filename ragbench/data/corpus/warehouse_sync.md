# Warehouse Sync

Warehouse sync copies tables from Harbor into your own data warehouse. Supported destinations are Snowflake, BigQuery, Redshift and Postgres.

## How syncs run

A sync reads changed rows since the last successful run and writes them to the destination. Harbor tracks progress with a high-water mark on each table, which is the largest updated timestamp that was copied. The first run of a new sync is always a full copy.

## Schedules

Syncs can run every 15 minutes, hourly or daily. The 15 minute schedule is only available on the Team and Enterprise plans. A sync that is still running when its next run is due is skipped rather than queued, so runs never overlap.

## Schema changes

When a new column appears in a source table, it is added to the destination automatically as a nullable column. Dropped columns are kept in the destination and filled with nulls, so downstream queries do not break. Type changes that would lose data, such as text to integer, pause the sync and send an alert instead.

## Deletes

By default, rows deleted in Harbor are not deleted in the destination. Turning on soft delete mode adds a boolean column named _harbor_deleted, which is set to true when the source row is removed. Hard delete mode removes the row in the destination but requires a primary key on the table.

## Credentials

Each destination needs a service account with write access to one schema. For Snowflake the recommended setup is a dedicated role and an extra small warehouse with auto-suspend set to 60 seconds, which keeps idle cost low.

## Troubleshooting

If a sync fails three times in a row it is paused and the sync owner is emailed. The sync log shows the failing statement and the error returned by the destination. Resuming a paused sync continues from the last high-water mark, so no rows are copied twice.
