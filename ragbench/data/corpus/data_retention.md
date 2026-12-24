# Data Retention

This document describes how long Harbor keeps each kind of data and how deletion works. Retention settings are managed by workspace owners.

## Default retention

Raw event data is kept for 13 months by default. Aggregated tables built by scheduled models are kept for as long as the model exists. Query history is kept for 90 days, and it is used for the slow-query report and for auditing who ran what.

## Custom retention

Enterprise workspaces can shorten raw event retention to as little as 30 days. Retention can also be extended up to 7 years for regulated industries, but extended retention is billed as cold storage at a lower rate than standard storage.

## Deleting a dataset

When a dataset is deleted it moves to a recycle bin for 14 days. During that window a workspace owner can restore it with all of its tables and permissions intact. After 14 days the dataset is purged and cannot be recovered by support.

## Right to erasure

To meet erasure requests, Harbor provides a user-level delete API. Calling it removes every event tied to the given user identifier across all datasets. Erasure jobs finish within 72 hours, and a confirmation record is written to the audit log when the job completes.

## Backups

Production databases are backed up every 6 hours. Backups are encrypted and stored in a second region, and they are kept for 35 days. Backups are used for disaster recovery only and cannot be used to restore an individual table that a customer deleted after the recycle bin window has passed.

## Legal holds

If a workspace is under a legal hold, all deletion is suspended, including scheduled retention cleanup. Only the Harbor legal team can place or lift a hold, and workspace owners see a banner while a hold is active.
