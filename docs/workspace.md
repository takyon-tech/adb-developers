# ADB Observatory route reference

221 operations on 172 paths. [OpenAPI 3.1](../openapi/workspace-v1.json) · [Calling an operation](../docs/operations.md) · [Developer home](../README.md)

`preview` links to the [typed contract](../openapi/adb-v1.json). `deployment` routes vary by workspace. `workspace-internal` identifies UI and service operations that can change without notice. `operational` routes describe service status. Use approved access only. Field hints show names read directly by handlers and omit fields handled by helpers. A dash means no fields inferred.


## Auth

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /api/auth/login` | `login` | preview | — |
| `POST /api/auth/logout` | `logout` | preview | — |
| `GET /api/auth/me` | `get_api_auth_me` | workspace-internal | — |
| `POST /api/auth/password` | `post_api_auth_password` | workspace-internal | json `new_password`, `old_password`, `password` |
| `POST /api/auth/refresh` | `post_api_auth_refresh` | workspace-internal | — |

## Health

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /health` | `get_health` | workspace-internal | — |
| `GET /ready` | `get_ready` | workspace-internal | — |
| `GET /ready/licensed` | `get_ready_licensed` | operational | — |

## Admin

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/admin/audit` | `get_v1_admin_audit` | workspace-internal | query `limit` |
| `GET /v1/admin/costs` | `get_v1_admin_costs` | workspace-internal | query `window` |
| `GET /v1/admin/license` | `get_v1_admin_license` | operational | — |
| `GET /v1/admin/queries/{qid}` | `get_v1_admin_queries_qid` | workspace-internal | — |
| `GET /v1/admin/users` | `get_v1_admin_users` | workspace-internal | — |
| `POST /v1/admin/users` | `post_v1_admin_users` | workspace-internal | json `email`, `password`, `role`, `username` |
| `PATCH /v1/admin/users/{username}` | `patch_v1_admin_users_username` | workspace-internal | json `is_active` |

## Ai

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/ai/budget` | `post_v1_ai_budget` | workspace-internal | json `token_model` |
| `POST /v1/ai/chunk` | `post_v1_ai_chunk` | workspace-internal | — |
| `GET /v1/ai/corpus` | `get_v1_ai_corpus` | workspace-internal | — |
| `POST /v1/ai/embed` | `post_v1_ai_embed` | workspace-internal | json `table`, `text_col` |
| `POST /v1/ai/enrich` | `post_v1_ai_enrich` | workspace-internal | json `kind`, `model`, `schema`, `verb` |
| `POST /v1/ai/hybrid` | `post_v1_ai_hybrid` | workspace-internal | json `query`, `table`, `top` |
| `POST /v1/ai/keep_hits` | `post_v1_ai_keep_hits` | workspace-internal | json `top` |
| `GET /v1/ai/prompts` | `get_v1_ai_prompts` | workspace-internal | — |
| `POST /v1/ai/prompts` | `post_v1_ai_prompts` | workspace-internal | json `instructions`, `name`, `pipeline` |
| `DELETE /v1/ai/prompts/{pid}` | `delete_v1_ai_prompts_pid` | workspace-internal | — |
| `PATCH /v1/ai/prompts/{pid}` | `patch_v1_ai_prompts_pid` | workspace-internal | json `instructions`, `name` |
| `POST /v1/ai/retrieve` | `post_v1_ai_retrieve` | workspace-internal | json `instructions`, `max_tokens_in`, `method`, `query`, `table`, `threadId`, `thread_id`, `top` |
| `GET /v1/ai/runs` | `get_v1_ai_runs` | workspace-internal | — |
| `GET /v1/ai/runs/{run_id}` | `get_v1_ai_runs_run_id` | workspace-internal | — |
| `GET /v1/ai/session` | `get_v1_ai_session` | workspace-internal | — |
| `PUT /v1/ai/session` | `put_v1_ai_session` | workspace-internal | — |
| `GET /v1/ai/traces` | `get_v1_ai_traces` | workspace-internal | — |

## Analyses

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/analyses` | `get_v1_analyses` | workspace-internal | — |
| `POST /v1/analyses` | `post_v1_analyses` | workspace-internal | json `name` |
| `DELETE /v1/analyses/{aid}` | `delete_v1_analyses_aid` | workspace-internal | — |
| `GET /v1/analyses/{aid}` | `get_v1_analyses_aid` | workspace-internal | — |
| `PATCH /v1/analyses/{aid}` | `patch_v1_analyses_aid` | workspace-internal | — |
| `DELETE /v1/analyses/{aid}/share` | `delete_v1_analyses_aid_share` | workspace-internal | query `grantee` · json `grantee` |
| `GET /v1/analyses/{aid}/share` | `get_v1_analyses_aid_share` | workspace-internal | — |
| `POST /v1/analyses/{aid}/share` | `post_v1_analyses_aid_share` | workspace-internal | json `can_edit`, `grantee`, `username` |

## Ask

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/ask` | `post_v1_ask` | workspace-internal | json `q`, `question` |

## Billing

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/billing` | `get_v1_billing` | workspace-internal | query `window` |

## Catalog

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/catalog/hydrate` | `post_v1_catalog_hydrate` | deployment | json `ident` |
| `GET /v1/catalog/lake` | `get_v1_catalog_lake` | deployment | — |
| `POST /v1/catalog/load` | `post_v1_catalog_load` | deployment | — |
| `GET /v1/catalog/pins` | `get_v1_catalog_pins` | deployment | — |
| `GET /v1/catalog/preload` | `get_v1_catalog_preload` | deployment | — |
| `PUT /v1/catalog/preload` | `put_v1_catalog_preload` | deployment | json `enabled`, `sql` |
| `GET /v1/catalog/stats` | `get_v1_catalog_stats` | deployment | — |
| `POST /v1/catalog/system/attach` | `post_v1_catalog_system_attach` | deployment | json `cap` |
| `GET /v1/catalog/tables` | `tables` | preview | — |
| `DELETE /v1/catalog/tables/{name}` | `delete_v1_catalog_tables_name` | deployment | — |
| `GET /v1/catalog/tables/{name}` | `describe` | preview | — |
| `DELETE /v1/catalog/tables/{name}/pin` | `delete_v1_catalog_tables_name_pin` | deployment | — |
| `POST /v1/catalog/tables/{name}/pin` | `post_v1_catalog_tables_name_pin` | deployment | — |
| `GET /v1/catalog/tables/{name}/preview` | `get_v1_catalog_tables_name_preview` | deployment | query `limit` |
| `POST /v1/catalog/tables/{name}/save` | `post_v1_catalog_tables_name_save` | deployment | — |

## Cells

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/cells` | `get_v1_cells` | workspace-internal | — |

## Chat

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/chat/cancel` | `post_v1_chat_cancel` | workspace-internal | json `threadId`, `thread_id` |
| `GET /v1/chat/commands` | `get_v1_chat_commands` | workspace-internal | query `mode` |
| `POST /v1/chat/completions` | `post_v1_chat_completions` | workspace-internal | — |
| `POST /v1/chat/confirm` | `post_v1_chat_confirm` | workspace-internal | json `threadId`, `thread_id` |
| `GET /v1/chat/pending` | `get_v1_chat_pending` | workspace-internal | query `threadId`, `thread_id` |
| `POST /v1/chat/retrieve` | `post_v1_chat_retrieve` | workspace-internal | — |
| `GET /v1/chat/status` | `get_v1_chat_status` | workspace-internal | — |
| `GET /v1/chat/threads` | `get_v1_chat_threads` | workspace-internal | query `status` |
| `POST /v1/chat/threads` | `post_v1_chat_threads` | workspace-internal | json `mode`, `model`, `title` |
| `DELETE /v1/chat/threads/{thread_id}` | `delete_v1_chat_threads_thread_id` | workspace-internal | — |
| `GET /v1/chat/threads/{thread_id}` | `get_v1_chat_threads_thread_id` | workspace-internal | — |
| `PATCH /v1/chat/threads/{thread_id}` | `patch_v1_chat_threads_thread_id` | workspace-internal | json `mode`, `model`, `status`, `title` |
| `DELETE /v1/chat/threads/{thread_id}/messages` | `delete_v1_chat_threads_thread_id_messages` | workspace-internal | — |
| `POST /v1/chat/threads/{thread_id}/messages` | `post_v1_chat_threads_thread_id_messages` | workspace-internal | json `messages` |

## Compute pools

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/compute-pools` | `get_v1_compute_pools` | workspace-internal | — |

## Connections

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/connections` | `get_v1_connections` | workspace-internal | — |
| `POST /v1/connections` | `post_v1_connections` | workspace-internal | json `api_token`, `bearer_token`, `dbname`, `dbuser`, `endpoint`, `host`, `kind`, `name`, `password`, `port`, `share` |
| `GET /v1/connections/kinds` | `get_v1_connections_kinds` | workspace-internal | — |
| `GET /v1/connections/oauth/{kind}/callback` | `get_v1_connections_oauth_kind_callback` | workspace-internal | query `code`, `error`, `state` |
| `POST /v1/connections/oauth/{kind}/start` | `post_v1_connections_oauth_kind_start` | workspace-internal | json `host`, `instance`, `name`, `org` |
| `POST /v1/connections/probe` | `post_v1_connections_probe` | workspace-internal | json `api_token`, `bearer_token`, `dbname`, `dbuser`, `endpoint`, `host`, `kind`, `password`, `port` |
| `GET /v1/connections/runners` | `get_v1_connections_runners` | workspace-internal | — |
| `GET /v1/connections/runners/{connector_id}` | `get_v1_connections_runners_connector_id` | workspace-internal | — |
| `POST /v1/connections/runners/{connector_id}/start` | `post_v1_connections_runners_connector_id_start` | workspace-internal | — |
| `DELETE /v1/connections/{cid}` | `delete_v1_connections_cid` | workspace-internal | — |
| `GET /v1/connections/{cid}/columns` | `get_v1_connections_cid_columns` | workspace-internal | query `object`, `object_id`, `table` |
| `POST /v1/connections/{cid}/import` | `post_v1_connections_cid_import` | workspace-internal | json `date_from`, `date_to`, `ident`, `object`, `object_id`, `table` |
| `GET /v1/connections/{cid}/objects` | `get_v1_connections_cid_objects` | workspace-internal | query `prefix` |
| `GET /v1/connections/{cid}/preview` | `get_v1_connections_cid_preview` | workspace-internal | query `object`, `object_id`, `table` |
| `POST /v1/connections/{cid}/test` | `post_v1_connections_cid_test` | workspace-internal | json `password` |

## Context

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/context/explain` | `explainContext` | preview | — |
| `GET /v1/context/manifests/{manifest_id}` | `manifest` | preview | — |
| `GET /v1/context/manifests/{manifest_id}/evidence` | `get_v1_context_manifests_manifest_id_evidence` | deployment | query `limit`, `offset` |
| `GET /v1/context/manifests/{manifest_id}/explain` | `get_v1_context_manifests_manifest_id_explain` | deployment | — |
| `POST /v1/context/manifests/{manifest_id}/outcome` | `post_v1_context_manifests_manifest_id_outcome` | deployment | — |
| `GET /v1/context/manifests/{manifest_id}/outcomes` | `get_v1_context_manifests_manifest_id_outcomes` | deployment | — |
| `GET /v1/context/manifests/{manifest_id}/plan` | `get_v1_context_manifests_manifest_id_plan` | deployment | — |
| `GET /v1/context/manifests/{manifest_id}/runs` | `get_v1_context_manifests_manifest_id_runs` | deployment | — |
| `GET /v1/context/manifests/{manifest_id}/sources` | `get_v1_context_manifests_manifest_id_sources` | deployment | — |
| `GET /v1/context/manifests/{manifest_id}/trace` | `get_v1_context_manifests_manifest_id_trace` | deployment | — |
| `GET /v1/context/manifests/{manifest_id}/why` | `get_v1_context_manifests_manifest_id_why` | deployment | query `limit` |
| `GET /v1/context/plans` | `get_v1_context_plans` | deployment | — |
| `POST /v1/context/plans` | `post_v1_context_plans` | deployment | json `name`, `plan` |
| `POST /v1/context/plans/explain` | `post_v1_context_plans_explain` | deployment | — |
| `POST /v1/context/plans/validate` | `post_v1_context_plans_validate` | deployment | — |
| `DELETE /v1/context/plans/{name}` | `delete_v1_context_plans_name` | deployment | — |
| `GET /v1/context/plans/{name}` | `get_v1_context_plans_name` | deployment | — |
| `POST /v1/context/replay` | `post_v1_context_replay` | deployment | json `manifest_id` |
| `POST /v1/context/run` | `runContext` | preview | — |
| `GET /v1/context/runs` | `get_v1_context_runs` | deployment | query `before`, `limit`, `scope` |
| `GET /v1/context/subscriptions` | `get_v1_context_subscriptions` | deployment | — |
| `POST /v1/context/subscriptions` | `post_v1_context_subscriptions` | deployment | json `key`, `manifest_id`, `view` |
| `DELETE /v1/context/subscriptions/{subscription_id}` | `delete_v1_context_subscriptions_subscription_id` | deployment | — |
| `GET /v1/context/subscriptions/{subscription_id}/events` | `get_v1_context_subscriptions_subscription_id_events` | deployment | — |
| `GET /v1/context/subscriptions/{subscription_id}/notices` | `get_v1_context_subscriptions_subscription_id_notices` | deployment | query `since` |
| `POST /v1/context/validate` | `validateContext` | preview | — |
| `GET /v1/context/views` | `get_v1_context_views` | deployment | — |
| `POST /v1/context/views` | `post_v1_context_views` | deployment | json `name`, `partition_column`, `refresh`, `select_text` |
| `DELETE /v1/context/views/{name}` | `delete_v1_context_views_name` | deployment | json `name` |
| `GET /v1/context/views/{name}` | `get_v1_context_views_name` | deployment | — |
| `GET /v1/context/views/{name}/admission` | `get_v1_context_views_name_admission` | deployment | — |
| `GET /v1/context/views/{name}/changes` | `get_v1_context_views_name_changes` | deployment | query `limit`, `since` |
| `GET /v1/context/views/{name}/late` | `get_v1_context_views_name_late` | deployment | query `limit` |
| `GET /v1/context/views/{name}/partitions` | `get_v1_context_views_name_partitions` | deployment | query `limit`, `offset` |
| `POST /v1/context/views/{name}/refresh` | `post_v1_context_views_name_refresh` | deployment | — |
| `GET /v1/context/views/{name}/why` | `get_v1_context_views_name_why` | deployment | query `key`, `limit`, `since` |

## Deployment

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/deployment` | `get_v1_deployment` | workspace-internal | — |

## Evaluations

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/evaluations` | `get_v1_evaluations` | deployment | — |
| `POST /v1/evaluations` | `post_v1_evaluations` | deployment | json `directory` |
| `GET /v1/evaluations/compare` | `get_v1_evaluations_compare` | deployment | query `left`, `right` |
| `GET /v1/evaluations/{run_id}` | `get_v1_evaluations_run_id` | deployment | — |

## Git

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `DELETE /v1/git/credential` | `delete_v1_git_credential` | workspace-internal | — |
| `GET /v1/git/credential` | `get_v1_git_credential` | workspace-internal | — |
| `PUT /v1/git/credential` | `put_v1_git_credential` | workspace-internal | json `login`, `token` |
| `GET /v1/git/repos` | `get_v1_git_repos` | workspace-internal | — |
| `POST /v1/git/repos` | `post_v1_git_repos` | workspace-internal | json `branch`, `name`, `url` |
| `DELETE /v1/git/repos/{slug}` | `delete_v1_git_repos_slug` | workspace-internal | — |
| `GET /v1/git/repos/{slug}` | `get_v1_git_repos_slug` | workspace-internal | — |
| `GET /v1/git/repos/{slug}/branches` | `get_v1_git_repos_slug_branches` | workspace-internal | — |
| `POST /v1/git/repos/{slug}/checkout` | `post_v1_git_repos_slug_checkout` | workspace-internal | json `branch`, `create` |
| `POST /v1/git/repos/{slug}/commit` | `post_v1_git_repos_slug_commit` | workspace-internal | json `message`, `paths` |
| `GET /v1/git/repos/{slug}/log` | `get_v1_git_repos_slug_log` | workspace-internal | — |
| `POST /v1/git/repos/{slug}/pull` | `post_v1_git_repos_slug_pull` | workspace-internal | — |
| `POST /v1/git/repos/{slug}/push` | `post_v1_git_repos_slug_push` | workspace-internal | — |

## Jobs

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/jobs` | `get_v1_jobs` | deployment | — |
| `POST /v1/jobs` | `post_v1_jobs` | deployment | json `name`, `schedule`, `sql`, `warehouse_id` |
| `POST /v1/jobs/{jid}/run` | `post_v1_jobs_jid_run` | deployment | — |

## Lake

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/lake` | `get_v1_lake` | workspace-internal | — |
| `POST /v1/lake/hydrate` | `post_v1_lake_hydrate` | workspace-internal | json `key` |

## Marketplace

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/marketplace` | `get_v1_marketplace` | workspace-internal | — |
| `POST /v1/marketplace/listings/{listing_id}/connect` | `post_v1_marketplace_listings_listing_id_connect` | workspace-internal | json `name`, `profile`, `share` |
| `POST /v1/marketplace/listings/{listing_id}/request` | `post_v1_marketplace_listings_listing_id_request` | workspace-internal | json `company`, `note` |

## Platform

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/platform` | `get_v1_platform` | workspace-internal | — |

## Policy

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/policy/simulate` | `post_v1_policy_simulate` | workspace-internal | json `document`, `in_force`, `subject`, `tenant` |

## Runs

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `DELETE /v1/runs` | `delete_v1_runs` | workspace-internal | — |
| `GET /v1/runs` | `get_v1_runs` | workspace-internal | — |

## Sessions

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/sessions` | `get_v1_sessions` | deployment | — |
| `POST /v1/sessions` | `bindSession` | preview | — |
| `DELETE /v1/sessions/{session_id}` | `delete_v1_sessions_session_id` | deployment | query `graceful`, `respawn` · json `graceful`, `respawn` |
| `GET /v1/sessions/{session_id}` | `get_v1_sessions_session_id` | deployment | query `ensure` |
| `POST /v1/sessions/{session_id}/explain` | `post_v1_sessions_session_id_explain` | deployment | json `sql` |
| `POST /v1/sessions/{session_id}/queries` | `execute` | preview | — |
| `GET /v1/sessions/{session_id}/queries/{query_id}` | `page` | preview | — |
| `POST /v1/sessions/{session_id}/queries/{query_id}/cancel` | `cancel` | preview | — |
| `GET /v1/sessions/{session_id}/queries/{query_id}/status` | `get_v1_sessions_session_id_queries_query_id_status` | deployment | — |

## Settings

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/settings` | `get_v1_settings` | workspace-internal | — |
| `PATCH /v1/settings` | `patch_v1_settings` | workspace-internal | json `cwd`, `max_rows` |
| `POST /v1/settings` | `post_v1_settings` | workspace-internal | json `cwd`, `max_rows` |

## Shares

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/shares` | `get_v1_shares` | workspace-internal | — |
| `POST /v1/shares/listings` | `post_v1_shares_listings` | workspace-internal | json `blurb`, `pack_id`, `title`, `visibility` |
| `POST /v1/shares/listings/{listing_id}/request` | `post_v1_shares_listings_listing_id_request` | workspace-internal | — |
| `POST /v1/shares/opensharing/pull` | `post_v1_shares_opensharing_pull` | workspace-internal | json `connection_id`, `profile`, `schema`, `share`, `table` |
| `POST /v1/shares/opensharing/test` | `post_v1_shares_opensharing_test` | workspace-internal | json `profile` |
| `POST /v1/shares/packs` | `post_v1_shares_packs` | workspace-internal | json `as_of`, `expires_at`, `name`, `tables`, `tenant` |
| `DELETE /v1/shares/packs/{pack_id}` | `delete_v1_shares_packs_pack_id` | workspace-internal | — |
| `DELETE /v1/shares/packs/{pack_id}/grants` | `delete_v1_shares_packs_pack_id_grants` | workspace-internal | query `grantee` |
| `POST /v1/shares/packs/{pack_id}/grants` | `post_v1_shares_packs_pack_id_grants` | workspace-internal | json `grantee` |
| `POST /v1/shares/packs/{pack_id}/import` | `post_v1_shares_packs_pack_id_import` | workspace-internal | — |
| `POST /v1/shares/requests/{request_id}/approve` | `post_v1_shares_requests_request_id_approve` | workspace-internal | — |
| `POST /v1/shares/requests/{request_id}/reject` | `post_v1_shares_requests_request_id_reject` | workspace-internal | — |

## Snippets

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/snippets` | `get_v1_snippets` | workspace-internal | — |
| `POST /v1/snippets` | `post_v1_snippets` | workspace-internal | json `name`, `sql` |
| `DELETE /v1/snippets/{sid}` | `delete_v1_snippets_sid` | workspace-internal | — |
| `GET /v1/snippets/{sid}` | `get_v1_snippets_sid` | workspace-internal | — |
| `PATCH /v1/snippets/{sid}` | `patch_v1_snippets_sid` | workspace-internal | json `name`, `sql` |

## Sso

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/sso` | `get_v1_sso` | workspace-internal | — |

## Storage

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/storage` | `get_v1_storage` | workspace-internal | query `path` |
| `DELETE /v1/storage/file` | `delete_v1_storage_file` | workspace-internal | query `path` |
| `GET /v1/storage/file` | `get_v1_storage_file` | workspace-internal | query `path` |
| `POST /v1/storage/load` | `post_v1_storage_load` | workspace-internal | json `delimiter`, `format`, `header`, `ident`, `path` |
| `POST /v1/storage/mkdir` | `post_v1_storage_mkdir` | workspace-internal | json `path` |
| `GET /v1/storage/preview` | `get_v1_storage_preview` | workspace-internal | query `path` |
| `POST /v1/storage/rename` | `post_v1_storage_rename` | workspace-internal | json `dest`, `name`, `path` |
| `GET /v1/storage/tree` | `get_v1_storage_tree` | workspace-internal | — |
| `POST /v1/storage/upload` | `post_v1_storage_upload` | workspace-internal | — |

## Usage

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/usage` | `get_v1_usage` | workspace-internal | query `user`, `window` |
| `GET /v1/usage/price-book` | `get_v1_usage_price_book` | workspace-internal | — |
| `GET /v1/usage/quotas` | `get_v1_usage_quotas` | workspace-internal | query `end`, `start`, `tenant` |
| `PUT /v1/usage/quotas` | `put_v1_usage_quotas` | workspace-internal | json `action`, `limit`, `meter`, `window` |

## Warehouses

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/warehouses` | `get_v1_warehouses` | workspace-internal | — |
| `POST /v1/warehouses` | `post_v1_warehouses` | workspace-internal | json `auto_resume`, `auto_suspend_sec`, `comment`, `engine`, `name`, `size` |
| `GET /v1/warehouses/sizes` | `get_v1_warehouses_sizes` | workspace-internal | — |
| `DELETE /v1/warehouses/{wid}` | `delete_v1_warehouses_wid` | workspace-internal | — |
| `GET /v1/warehouses/{wid}` | `get_v1_warehouses_wid` | workspace-internal | — |
| `PATCH /v1/warehouses/{wid}` | `patch_v1_warehouses_wid` | workspace-internal | — |
| `DELETE /v1/warehouses/{wid}/acl` | `delete_v1_warehouses_wid_acl` | workspace-internal | query `username` |
| `GET /v1/warehouses/{wid}/acl` | `get_v1_warehouses_wid_acl` | workspace-internal | — |
| `POST /v1/warehouses/{wid}/acl` | `post_v1_warehouses_wid_acl` | workspace-internal | json `perm`, `username` |
| `POST /v1/warehouses/{wid}/pause` | `post_v1_warehouses_wid_pause` | workspace-internal | — |
| `POST /v1/warehouses/{wid}/resize` | `post_v1_warehouses_wid_resize` | workspace-internal | — |
| `POST /v1/warehouses/{wid}/start` | `post_v1_warehouses_wid_start` | workspace-internal | — |
| `GET /v1/warehouses/{wid}/status` | `get_v1_warehouses_wid_status` | workspace-internal | — |
| `POST /v1/warehouses/{wid}/stop` | `post_v1_warehouses_wid_stop` | workspace-internal | — |

## Worksheets

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/worksheets` | `get_v1_worksheets` | workspace-internal | — |
| `POST /v1/worksheets` | `post_v1_worksheets` | workspace-internal | json `name`, `params_json`, `sql`, `viz_json` |
| `POST /v1/worksheets/export-sql` | `post_v1_worksheets_export_sql` | workspace-internal | json `name`, `sql` |
| `DELETE /v1/worksheets/{sheet_id}` | `delete_v1_worksheets_sheet_id` | workspace-internal | — |
| `GET /v1/worksheets/{sheet_id}` | `get_v1_worksheets_sheet_id` | workspace-internal | — |
| `PATCH /v1/worksheets/{sheet_id}` | `patch_v1_worksheets_sheet_id` | workspace-internal | json `name`, `params_json`, `sql`, `viz_json` |
| `DELETE /v1/worksheets/{sheet_id}/share` | `delete_v1_worksheets_sheet_id_share` | workspace-internal | query `grantee` · json `grantee` |
| `GET /v1/worksheets/{sheet_id}/share` | `get_v1_worksheets_sheet_id_share` | workspace-internal | — |
| `POST /v1/worksheets/{sheet_id}/share` | `post_v1_worksheets_sheet_id_share` | workspace-internal | json `can_edit`, `grantee`, `username` |
| `POST /v1/worksheets/{sheet_id}/to-files` | `post_v1_worksheets_sheet_id_to_files` | workspace-internal | — |
