# ADB ACE route reference

36 operations on 31 paths. [OpenAPI 3.1](../openapi/ace-v1.json) · [Calling an operation](../docs/operations.md) · [Developer home](../README.md)

`preview` links to the [typed contract](../openapi/adb-v1.json). `deployment` routes vary by workspace. `workspace-internal` identifies UI and service operations that can change without notice. `operational` routes describe service status. Use approved access only. Field hints show names read directly by handlers and omit fields handled by helpers. A dash means no fields inferred.

Start with [a plan, execution and evidence](../docs/context.md). Use the manifest ID to retrieve sources or a trace, the plan name for saved definitions, and the subscription ID for events or notices. The 36 entries here are included in the [workspace total](workspace.md).


## Explain

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/context/explain` | `explainContext` | preview | — |

## Manifests

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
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

## Plans

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/context/plans` | `get_v1_context_plans` | deployment | — |
| `POST /v1/context/plans` | `post_v1_context_plans` | deployment | json `name`, `plan` |
| `POST /v1/context/plans/explain` | `post_v1_context_plans_explain` | deployment | — |
| `POST /v1/context/plans/validate` | `post_v1_context_plans_validate` | deployment | — |
| `DELETE /v1/context/plans/{name}` | `delete_v1_context_plans_name` | deployment | — |
| `GET /v1/context/plans/{name}` | `get_v1_context_plans_name` | deployment | — |

## Replay

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/context/replay` | `post_v1_context_replay` | deployment | json `manifest_id` |

## Run

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/context/run` | `runContext` | preview | — |

## Runs

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/context/runs` | `get_v1_context_runs` | deployment | query `before`, `limit`, `scope` |

## Subscriptions

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `GET /v1/context/subscriptions` | `get_v1_context_subscriptions` | deployment | — |
| `POST /v1/context/subscriptions` | `post_v1_context_subscriptions` | deployment | json `key`, `manifest_id`, `view` |
| `DELETE /v1/context/subscriptions/{subscription_id}` | `delete_v1_context_subscriptions_subscription_id` | deployment | — |
| `GET /v1/context/subscriptions/{subscription_id}/events` | `get_v1_context_subscriptions_subscription_id_events` | deployment | — |
| `GET /v1/context/subscriptions/{subscription_id}/notices` | `get_v1_context_subscriptions_subscription_id_notices` | deployment | query `since` |

## Validate

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
| `POST /v1/context/validate` | `validateContext` | preview | — |

## Views

| Method and path | SDK operation ID | Scope | Observed field names |
|---|---|---|---|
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
