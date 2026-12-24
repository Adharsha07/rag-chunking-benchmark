# Security and Access Control

Harbor uses role-based access control. This page explains the roles, how sign-in works, and the controls available to administrators.

## Roles

There are four roles. Viewers can open dashboards and run saved queries. Analysts can also write new queries and build charts. Editors can create datasets, models and syncs. Admins can manage users, billing and security settings. A user has exactly one role per workspace.

## Sign-in

Users sign in with email and password or through single sign-on. Passwords must be at least 12 characters long. Two-factor authentication can be made mandatory by an admin, and when it is mandatory, users without it are asked to enrol at their next sign-in.

## Single sign-on

Enterprise workspaces can connect an identity provider using SAML 2.0 or OpenID Connect. When single sign-on is enforced, password sign-in is disabled for everyone except one break-glass admin account, which is kept for emergencies when the identity provider is down.

## Sessions

Web sessions expire after 12 hours of inactivity. Admins can sign out all sessions for a user from the Members page, which is the recommended step when a laptop is lost.

## IP allowlists

Admins can restrict access to a list of IP ranges in CIDR notation. Requests from outside the allowlist are rejected, including API requests. Up to 50 ranges can be added to one workspace.

## Encryption

All data is encrypted at rest with AES-256 and in transit with TLS 1.2 or higher. Enterprise customers can bring their own encryption key, and revoking that key makes the workspace data unreadable within one hour.

## Audit log

Every permission change, export and sign-in is written to the audit log. The audit log is kept for one year and can be exported as CSV or streamed to an external security tool.
