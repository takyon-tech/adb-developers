# Observatory source adapters

66 registry entries across seven families, including one alias. [Try a connection](../connectors/README.md) · [Machine-readable catalog](../connectors/catalog.json)

The catalog includes configuration schemas, credential **field names**, package requirements and static object IDs. Check live availability with `GET /v1/connections/kinds`. An empty object list can mean discovery happens at run time. All entries describe bounded pulls. Oracle is planned. OpenSharing is an alias for Delta Sharing.

## SaaS and HTTPS APIs (47)

| Source | ID | Declared capabilities | Static objects |
|---|---|---|---|
| Aha! | `aha` | test, list_objects, preview, pull | `ideas`, `products`, `tasks` |
| Amplitude | `amplitude` | test, list_objects, preview, pull | `events`, `cohorts` |
| Anaplan | `anaplan` | test, list_objects, preview, pull | `users`, `audit` |
| Anthropic | `anthropic` | test, list_objects, preview, pull | `users`, `usage` |
| Atlassian audit logs | `atlassian_audit` | test, list_objects, preview, pull | `audit_events` |
| Celigo | `celigo` | test, list_objects, preview, pull | `audit` |
| Confluence | `confluence` | test, list_objects, preview, pull | `spaces`, `pages`, `comments` |
| Cursor audit logs | `cursor_audit` | test, list_objects, preview, pull | `audit` |
| Cursor organization | `cursor_org` | test, list_objects, preview, pull | `members`, `groups` |
| Dynamics 365 | `dynamics365` | test, list_objects, preview, pull | `accounts`, `contacts`, `opportunities` |
| GitHub | `github_api` | test, list_objects, preview, pull | `repositories`, `issues`, `pull_requests`, `commits`, `issue_comments` |
| Glean | `glean` | test, list_objects, preview, pull | `shortcuts` |
| Gmail | `gmail` | test, list_objects, preview, pull | `labels`, `messages` |
| Google Ads | `google_ads` | test, list_objects, preview, pull | `campaigns` |
| Google Analytics | `google_analytics` | test, list_objects, preview, pull | `reports` |
| Google Search Console | `google_search_console` | test, list_objects, preview, pull | `search_analytics` |
| HTTPS / REST | `https` | test, list_objects, preview, pull | — |
| HubSpot | `hubspot` | test, list_objects, preview, pull | `contacts`, `companies`, `deals` |
| Jira | `jira` | test, list_objects, preview, pull | `projects`, `issues`, `issue_comments` |
| LinkedIn Ads | `linkedin_ads` | test, list_objects, preview, pull | `ad_accounts`, `campaigns` |
| Marketo | `marketo` | test, list_objects, preview, pull | `leads`, `lists` |
| Meta Ads | `meta_ads` | test, list_objects, preview, pull | `adaccounts`, `campaigns` |
| Monday.com | `monday` | test, list_objects, preview, pull | `boards`, `users` |
| NetSuite | `netsuite` | test, list_objects, preview, pull | `customer`, `invoice` |
| Netskope logs | `netskope_logs` | test, list_objects, preview, pull | `events` |
| Notion | `notion` | test, list_objects, preview, pull | `databases`, `pages` |
| OpenAI | `openai_admin` | test, list_objects, preview, pull | `users`, `costs`, `audit` |
| Outlook | `outlook` | test, list_objects, preview, pull | `mail_folders`, `messages` |
| PagerDuty | `pagerduty` | test, list_objects, preview, pull | `incidents`, `services` |
| Pendo | `pendo` | test, list_objects, preview, pull | `visitors`, `events` |
| Reddit Ads | `reddit_ads` | test, list_objects, preview, pull | `ad_accounts` |
| Salesforce | `salesforce` | test, list_objects, preview, pull | `Account`, `Opportunity`, `Contact`, `Lead` |
| Salesforce Marketing Cloud | `sfmc` | test, list_objects, preview, pull | `journeys` |
| SendGrid | `sendgrid` | test, list_objects, preview, pull | `subusers`, `access` |
| ServiceNow | `servicenow` | test, list_objects, preview, pull | `incident`, `sys_user` |
| Smartsheet | `smartsheet` | test, list_objects, preview, pull | `sheets` |
| Square | `square` | test, list_objects, preview, pull | `payments`, `orders`, `catalog` |
| Strac | `strac` | test, list_objects, preview, pull | `audit` |
| TikTok Ads | `tiktok_ads` | test, list_objects, preview, pull | `advertisers` |
| Verkada | `verkada` | test, list_objects, preview, pull | `audit`, `users` |
| Wiz audit logs | `wiz_audit` | test, list_objects, preview, pull | `audit` |
| Workday HCM | `workday_hcm` | test, list_objects, preview, pull | `workers`, `orgs` |
| Workday reports | `workday_reports` | test, list_objects, preview, pull | `reports` |
| Workiva | `workiva` | test, list_objects, preview, pull | `users`, `audit` |
| Zendesk Support | `zendesk` | test, list_objects, preview, pull | `tickets`, `users`, `organizations` |
| Zip | `zip` | test, list_objects, preview, pull | `purchase_orders`, `invoices`, `vendors` |
| Zoho Books | `zoho_books` | test, list_objects, preview, pull | `invoices`, `contacts` |

## Relational databases (5)

| Source | ID | Declared capabilities | Static objects |
|---|---|---|---|
| MariaDB | `mariadb` | test, list_objects, preview, pull | — |
| MySQL | `mysql` | test, list_objects, preview, pull | — |
| Oracle | `oracle` | Planned | — |
| PostgreSQL | `postgres` | test, list_objects, preview, pull | — |
| SQL Server | `sqlserver` | test, list_objects, preview, pull | — |

## Cloud data warehouses (4)

| Source | ID | Declared capabilities | Static objects |
|---|---|---|---|
| Amazon Redshift | `redshift` | test, list_objects, preview, pull | — |
| BigQuery | `bigquery` | test, list_objects, preview, pull | — |
| Databricks SQL | `databricks` | test, list_objects, preview, pull | — |
| Snowflake | `snowflake` | test, list_objects, preview, pull | — |

## File services (4)

| Source | ID | Declared capabilities | Static objects |
|---|---|---|---|
| Google Drive | `google_drive` | test, list_objects, preview, pull | `files` |
| OneDrive | `onedrive` | test, list_objects, preview, pull | `files` |
| SFTP | `sftp` | test, list_objects, preview, pull | — |
| SharePoint | `sharepoint` | test, list_objects, preview, pull | `sites`, `lists`, `files` |

## Object storage (3)

| Source | ID | Declared capabilities | Static objects |
|---|---|---|---|
| Amazon S3 | `s3` | test, list_objects, preview, stage, import | — |
| Azure Blob Storage | `azure_blob` | test, list_objects, preview, stage, import | — |
| Google Cloud Storage | `gcs` | test, list_objects, preview, stage, import | — |

## Data sharing (2)

| Source | ID | Declared capabilities | Static objects |
|---|---|---|---|
| OpenSharing (alias) | `opensharing` | test, list_objects, pull | — |
| OpenSharing / Delta Sharing | `delta_sharing` | test, list_objects, pull | — |

## Streaming (1)

| Source | ID | Declared capabilities | Static objects |
|---|---|---|---|
| Kafka | `kafka` | test, list_objects, preview, pull | — |
