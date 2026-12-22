#include <ava.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    ava_session_opts_v2 opts = {0};
    opts.struct_size = sizeof(opts);
    opts.principal_token = getenv("AVA_PRINCIPAL_TOKEN");
    ava_status status = AVA_OK;
    ava_session_t *db = ava_session_open_v2(&opts, &status);
    if (!db) {
        fprintf(stderr, "Cannot open ADB session (%d)\n", (int)status);
        return 1;
    }
    ava_result_t *result = ava_select(db, "SELECT 7 AS n", &status);
    int ok = status == AVA_OK && result && ava_result_nrows(result) == 1 && ava_result_ncols(result) == 1;
    if (ok) {
        printf("%s: %d row\n", ava_result_col_name(result, 0), ava_result_nrows(result));
    } else {
        fprintf(stderr, "Unexpected query result (%d)\n", (int)status);
    }
    if (result) ava_result_free(result);
    ava_session_close(db);
    return ok ? 0 : 1;
}
