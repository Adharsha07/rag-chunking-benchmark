# Incident Response

This runbook is for the on-call engineer. It covers how incidents are declared, who is paged, and what must happen after the incident is resolved.

## Severity levels

A SEV1 is a full outage or data loss affecting many customers. A SEV2 is a major feature that is degraded, such as syncs running more than an hour late. A SEV3 is a minor bug with a workaround. Only SEV1 and SEV2 incidents page the on-call engineer outside business hours.

## Declaring an incident

Anyone can declare an incident by typing the incident command in the operations channel. The command opens a dedicated channel, starts a timeline document and pages the primary on-call. If the primary does not acknowledge within 5 minutes, the page escalates to the secondary on-call.

## Roles

Every SEV1 needs an incident commander, a communications lead and a scribe. The incident commander makes decisions and does not debug. The communications lead posts customer updates on the status page at least every 30 minutes until the incident is resolved.

## Mitigation first

The first goal is to stop customer impact, not to find the root cause. Rolling back the most recent deploy is the default first action when an incident starts within two hours of a release. Feature flags can be turned off from the admin console without a deploy.

## After the incident

A written postmortem is due within 5 business days for every SEV1 and SEV2. Postmortems are blameless and focus on how the system allowed the failure. Each postmortem must list action items with an owner and a due date, and open action items are reviewed in the weekly reliability meeting.

## On-call rotation

The rotation changes every Monday at 10:00 local time. Engineers are on call for one week at a time, and nobody is scheduled for two weeks in a row. On-call engineers receive a stipend for each week served.
