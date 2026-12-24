# Billing and Invoices

Harbor Analytics bills every workspace monthly. This page explains how charges are calculated, when invoices are sent, and what happens when a payment fails.

## Plans

There are three plans. The Starter plan is free and includes up to 5 seats and 10 GB of stored data. The Team plan costs $40 per seat per month and includes 500 GB of stored data. The Enterprise plan is priced by contract and adds single sign-on, audit exports and a named support engineer.

Storage above the plan allowance is charged at $0.023 per GB per month. Compute is metered separately in credits, and one credit equals one hour of a medium warehouse.

## Invoice timing

Invoices are generated on the first business day of each month and cover usage from the previous calendar month. Each invoice lists seats, storage and credits as separate line items. Workspace owners receive the invoice by email, and billing admins can download a PDF copy from the Billing tab.

## Failed payments

If a card payment fails, Harbor retries the charge three times over seven days. After the third failed retry the workspace is placed in read-only mode, which means dashboards still load but scheduled syncs and new queries are paused. Paying the outstanding balance lifts read-only mode within ten minutes.

## Refunds and credits

Seat charges are prorated when seats are removed in the middle of a cycle, and the difference is applied as account credit on the next invoice. Cash refunds are only issued for duplicate charges, and they must be requested within 60 days of the invoice date.

## Taxes

Sales tax or VAT is added based on the billing address on file. Customers with a valid tax exemption certificate can upload it under Billing settings, and the exemption applies from the next invoice onward. Past invoices are not reissued.
