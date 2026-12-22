#include <ava.h>
#include <stdlib.h>
#include <R.h>
#include <Rinternals.h>

/* Return the number of rows for one SELECT. Close native handles before calling into R. */
SEXP adb_row_count(SEXP sql) {
    if (TYPEOF(sql) != STRSXP || XLENGTH(sql) != 1 || STRING_ELT(sql, 0) == NA_STRING)
        Rf_error("Expected one SQL string");
    const char *query = Rf_translateCharUTF8(STRING_ELT(sql, 0));
    ava_session_opts_v2 opts = {0};
    opts.struct_size = sizeof(opts);
    opts.principal_token = getenv("AVA_PRINCIPAL_TOKEN");
    ava_status st = AVA_OK;
    ava_session_t *db = ava_session_open_v2(&opts, &st);
    if (!db) Rf_error("Cannot open ADB session (%d)", (int)st);
    ava_result_t *res = ava_select(db, query, &st);
    int count = res && st == AVA_OK ? ava_result_nrows(res) : -1;
    if (res) ava_result_free(res);
    ava_session_close(db);
    if (count < 0) Rf_error("ADB query failed (%d)", (int)st);
    return Rf_ScalarInteger(count);
}
