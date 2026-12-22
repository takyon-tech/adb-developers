#ifndef AVA_H
#define AVA_H
#ifdef __cplusplus
extern "C" {
#endif

#include <stddef.h>
#include <stdint.h>

#define AVA_ABI_VERSION 2

typedef enum ava_status {
  AVA_OK = 0,
  AVA_ERR_SQL = 1,
  AVA_ERR_NOT_FOUND = 2,
  AVA_ERR_TYPE = 3,
  AVA_ERR_LICENSE = 4,
  AVA_ERR_CANCELLED = 5,
  AVA_ERR_UNSUPPORTED = 6,
  AVA_ERR_CAPACITY = 7,
  AVA_ERR_DEADLINE = 8,
  AVA_ERR_MEMORY = 9,
  AVA_ERR_BUSY = 10,
  AVA_ERR_PRINCIPAL = 11
} ava_status;

typedef struct ava_session ava_session_t;
typedef struct ava_result ava_result_t;

typedef struct ava_session_opts {
  const char *license_file;
  int reserved;
} ava_session_opts;

typedef struct ava_session_opts_v2 {
  size_t struct_size;
  const char *license_file;
  const char *principal_token;
  const char *tenant;
  const char *subject;
  const char *roles_csv;
} ava_session_opts_v2;

typedef struct ava_col_view {
  const void *data;
  int type_id;
  int nrows;
} ava_col_view;

ava_session_t *ava_session_open(const ava_session_opts *opts, ava_status *st);
ava_session_t *ava_session_open_v2(const ava_session_opts_v2 *opts, ava_status *st);
void ava_session_close(ava_session_t *s);
/* 0 leaves that session limit. A figure above the session's is lowered to it. */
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
/* Engine table for this result, looked up in the result's session. Null if gone. */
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
/* "" when no statement has run. Valid until the next call on this session. */
const char *ava_last_snapshot(ava_session_t *s);
/* Token of the statement that made r. Valid until r is freed. */
const char *ava_result_snapshot(const ava_result_t *r);

typedef struct ava_stmt ava_stmt_t;
ava_stmt_t *ava_prepare(ava_session_t *s, const char *sql, ava_status *st);
ava_status ava_bind_null(ava_stmt_t *st, int idx);
ava_status ava_bind_i64(ava_stmt_t *st, int idx, int64_t v);
ava_status ava_bind_f64(ava_stmt_t *st, int idx, double v);
ava_status ava_bind_str(ava_stmt_t *st, int idx, const char *v);
ava_status ava_exec_stmt(ava_stmt_t *st);
ava_result_t *ava_select_stmt(ava_stmt_t *st, ava_status *out);
void ava_stmt_free(ava_stmt_t *st);

const char *ava_version(void);

#ifdef __cplusplus
}
#endif
#endif
