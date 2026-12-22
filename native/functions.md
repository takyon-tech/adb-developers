# Native C ABI 2

[Build and run](README.md) · [Core header](include/ava.h) · [License extension](include/ava_license.h)

Both tested Linux editions exported all 35 declarations. Extension methods are reached through a versioned function table. Edition and policy determine which calls succeed. Use `ava_core_usage_get` on Core Free.

## ava.h

```c
ava_session_t *ava_session_open(const ava_session_opts *opts, ava_status *st);
ava_session_t *ava_session_open_v2(const ava_session_opts_v2 *opts, ava_status *st);
void ava_session_close(ava_session_t *s);
ava_status ava_set_limits(ava_session_t *s, int64_t deadline_ms, int64_t memory_bytes);
const char *ava_last_error(ava_session_t *s);
ava_status ava_exec(ava_session_t *s, const char *sql);
ava_status ava_exec_ddl(ava_session_t *s, const char *sql);
ava_result_t *ava_select(ava_session_t *s, const char *sql, ava_status *st);
void ava_result_free(ava_result_t *r);
int ava_result_nrows(const ava_result_t *r);
int ava_result_ncols(const ava_result_t *r);
const char *ava_result_col_name(const ava_result_t *r, int col);
const char *ava_result_table(const ava_result_t *r);
void *ava_result_table_ptr(ava_result_t *r);
ava_status ava_result_page(ava_result_t *r, int offset, int n, ava_col_view *out);
ava_status ava_list_tables(ava_session_t *s, char ***names, int *n);
void ava_free_string_array(char **names, int n);
ava_status ava_describe_table(ava_session_t *s, const char *table,
                              char ***col_names, int **type_ids, int *ncols);
void ava_free_int_array(int *p);
ava_status ava_cancel(ava_session_t *s, const char *query_id);
ava_status ava_running(ava_session_t *s, char ***ids, char ***sqls, int *n);
const char *ava_last_query_id(ava_session_t *s);
const char *ava_last_snapshot(ava_session_t *s);
const char *ava_result_snapshot(const ava_result_t *r);
ava_stmt_t *ava_prepare(ava_session_t *s, const char *sql, ava_status *st);
ava_status ava_bind_null(ava_stmt_t *st, int idx);
ava_status ava_bind_i64(ava_stmt_t *st, int idx, int64_t v);
ava_status ava_bind_f64(ava_stmt_t *st, int idx, double v);
ava_status ava_bind_str(ava_stmt_t *st, int idx, const char *v);
ava_status ava_exec_stmt(ava_stmt_t *st);
ava_result_t *ava_select_stmt(ava_stmt_t *st, ava_status *out);
void ava_stmt_free(ava_stmt_t *st);
const char *ava_version(void);
```

## ava_license.h

```c
ava_status ava_core_usage_get(ava_core_usage *out, size_t bytes);
ava_status ava_license_api_get(uint32_t revision, ava_license_api *out, size_t bytes, size_t *required);
```
