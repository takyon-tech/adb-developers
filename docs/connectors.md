# Observatory source adapters

This catalog describes the source choices an administrator can configure. Check the connector picker on your workspace for availability. Drivers, vendor accounts, network access and administrator policies can restrict individual operations. The entries below describe source reads. They do not imply write access or continuous change capture.

| Source | Identifier | Operations to verify |
| --- | --- | --- |
| PostgreSQL | `postgres` | test, list, preview, pull |
| MySQL | `mysql` | test, list, preview, pull |
| SQL Server | `sqlserver` | test, list, preview, pull |
| MariaDB | `mariadb` | test, list, preview, pull |
| Oracle | `oracle` | Planned |
| Snowflake | `snowflake` | test, list, preview, pull |
| BigQuery | `bigquery` | test, list, preview, pull |
| Amazon Redshift | `redshift` | test, list, preview, pull |
| Databricks SQL | `databricks` | test, list, preview, pull |
| Amazon S3 | `s3` | test, list, preview, stage, import |
| Google Cloud Storage | `gcs` | test, list, preview, stage, import |
| Azure Blob Storage | `azure_blob` | test, list, preview, stage, import |
| SFTP | `sftp` | test, list, preview, pull |
| Google Drive | `google_drive` | test, list, preview, pull |
| SharePoint | `sharepoint` | test, list, preview, pull |
| OneDrive | `onedrive` | test, list, preview, pull |
| Kafka | `kafka` | test, list, preview, pull |
| OpenSharing / Delta Sharing | `delta_sharing` | test, list, pull |
| HTTPS / REST | `https` | test, list, preview, pull |
| Aha! | `aha` | test, list, preview, pull |
| Amplitude | `amplitude` | test, list, preview, pull |
| Anaplan | `anaplan` | test, list, preview, pull |
| Anthropic | `anthropic` | test, list, preview, pull |
| Cursor audit logs | `cursor_audit` | test, list, preview, pull |
| Cursor organization | `cursor_org` | test, list, preview, pull |
| Atlassian audit logs | `atlassian_audit` | test, list, preview, pull |
| Celigo | `celigo` | test, list, preview, pull |
| Confluence | `confluence` | test, list, preview, pull |
| Dynamics 365 | `dynamics365` | test, list, preview, pull |
| GitHub | `github_api` | test, list, preview, pull |
| Glean | `glean` | test, list, preview, pull |
| Gmail | `gmail` | test, list, preview, pull |
| Google Ads | `google_ads` | test, list, preview, pull |
| Google Analytics | `google_analytics` | test, list, preview, pull |
| Google Search Console | `google_search_console` | test, list, preview, pull |
| HubSpot | `hubspot` | test, list, preview, pull |
| Jira | `jira` | test, list, preview, pull |
| LinkedIn Ads | `linkedin_ads` | test, list, preview, pull |
| Marketo | `marketo` | test, list, preview, pull |
| Meta Ads | `meta_ads` | test, list, preview, pull |
| Monday.com | `monday` | test, list, preview, pull |
| Netskope logs | `netskope_logs` | test, list, preview, pull |
| NetSuite | `netsuite` | test, list, preview, pull |
| Notion | `notion` | test, list, preview, pull |
| OpenAI | `openai_admin` | test, list, preview, pull |
| Outlook | `outlook` | test, list, preview, pull |
| PagerDuty | `pagerduty` | test, list, preview, pull |
| Pendo | `pendo` | test, list, preview, pull |
| Reddit Ads | `reddit_ads` | test, list, preview, pull |
| Salesforce | `salesforce` | test, list, preview, pull |
| Salesforce Marketing Cloud | `sfmc` | test, list, preview, pull |
| SendGrid | `sendgrid` | test, list, preview, pull |
| ServiceNow | `servicenow` | test, list, preview, pull |
| Smartsheet | `smartsheet` | test, list, preview, pull |
| Square | `square` | test, list, preview, pull |
| Strac | `strac` | test, list, preview, pull |
| TikTok Ads | `tiktok_ads` | test, list, preview, pull |
| Verkada | `verkada` | test, list, preview, pull |
| Wiz audit logs | `wiz_audit` | test, list, preview, pull |
| Workday HCM | `workday_hcm` | test, list, preview, pull |
| Workday reports | `workday_reports` | test, list, preview, pull |
| Workiva | `workiva` | test, list, preview, pull |
| Zendesk Support | `zendesk` | test, list, preview, pull |
| Zip | `zip` | test, list, preview, pull |
| Zoho Books | `zoho_books` | test, list, preview, pull |

The OpenSharing alias resolves to the Delta Sharing adapter. For GitHub commits or issue comments, supply an owner and repository together. Verify page coverage before relying on counts. Kafka reads are bounded. For ingestion at scale, design checkpointing, retry and deduplication separately.
