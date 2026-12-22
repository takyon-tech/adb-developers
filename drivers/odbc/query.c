/* Direct driver test for Linux. Use a disposable session and a constant SQL statement. */
#include <sql.h>
#include <sqlext.h>
#include <stdio.h>
#include <string.h>

#define CHECK(call) do { if (!SQL_SUCCEEDED(call)) { \
    fprintf(stderr, "ODBC call failed on line %d\n", __LINE__); goto done; } } while (0)

int main(void) {
    SQLHENV env = SQL_NULL_HENV;
    SQLHDBC dbc = SQL_NULL_HDBC;
    SQLHSTMT stmt = SQL_NULL_HSTMT;
    SQLCHAR buffer[64] = {0};
    SQLLEN size = 0;
    int connected = 0, rc = 1;
    CHECK(SQLAllocHandle(SQL_HANDLE_ENV, SQL_NULL_HANDLE, &env));
    CHECK(SQLSetEnvAttr(env, SQL_ATTR_ODBC_VERSION, (SQLPOINTER)SQL_OV_ODBC3, 0));
    CHECK(SQLAllocHandle(SQL_HANDLE_DBC, env, &dbc));
    CHECK(SQLDriverConnect(dbc, NULL, (SQLCHAR *)"DRIVER=AVA;", SQL_NTS,
                           NULL, 0, NULL, SQL_DRIVER_NOPROMPT));
    connected = 1;
    CHECK(SQLAllocHandle(SQL_HANDLE_STMT, dbc, &stmt));
    CHECK(SQLExecDirect(stmt, (SQLCHAR *)"SELECT 7 AS n", SQL_NTS));
    CHECK(SQLFetch(stmt));
    CHECK(SQLGetData(stmt, 1, SQL_C_CHAR, buffer, sizeof buffer, &size));
    if (size == 1 && strcmp((const char *)buffer, "7") == 0 && SQLFetch(stmt) == SQL_NO_DATA) {
        puts("ODBC returned 7");
        rc = 0;
    }
done:
    if (stmt) SQLFreeHandle(SQL_HANDLE_STMT, stmt);
    if (connected) SQLDisconnect(dbc);
    if (dbc) SQLFreeHandle(SQL_HANDLE_DBC, dbc);
    if (env) SQLFreeHandle(SQL_HANDLE_ENV, env);
    return rc;
}
