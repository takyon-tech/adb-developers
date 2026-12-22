package com.avainformatics.ava.jdbc;

import java.sql.SQLException;

/**
 * JNI binding to the AVA C ABI. Package-private surface; nothing here is part
 * of the public JDBC contract.
 *
 * <p>Handles are opaque {@code long} values produced by the C ABI. A handle of
 * one kind is never passed where another is expected.
 */
final class AvaNative {

    /** AVA P_DATATYPE ids, from common/types.h. */
    static final int T_DOUBLE = 0;
    static final int T_FLOAT = 1;
    static final int T_INT = 2;
    static final int T_UINT = 3;
    static final int T_SHORT = 4;
    static final int T_USHORT = 5;
    static final int T_LONG = 6;
    static final int T_ULONG = 7;
    static final int T_CHAR = 8;
    static final int T_VARCHAR = 9;
    static final int T_DATE = 10;
    static final int T_TIME = 11;
    static final int T_BOOL = 12;
    static final int T_DATETIME = 13;
    static final int T_TOKEN = 14;
    static final int T_VIRTUAL = 15;
    static final int T_VECTYPE = 16;
    static final int T_DATETIME2 = 17;
    static final int T_DATETIME2TZ = 18;

    private static volatile Throwable loadError;
    private static volatile boolean loaded;

    private AvaNative() {
    }

    /**
     * Loads the native library once. Honours {@code ava.jdbc.library.path} for
     * an explicit .so path, then falls back to the usual java.library.path
     * lookup for {@code avajdbc}.
     */
    static synchronized void ensureLoaded() throws SQLException {
        if (loaded) {
            return;
        }
        if (loadError != null) {
            throw new SQLException("AVA JDBC native library unavailable", loadError);
        }
        try {
            String explicit = System.getProperty("ava.jdbc.library.path");
            if (explicit != null && !explicit.isEmpty()) {
                System.load(explicit);
            } else {
                System.loadLibrary("avajdbc");
            }
            loaded = true;
        } catch (Throwable t) {
            loadError = t;
            throw new SQLException(
                    "Could not load AVA JDBC native library. Set -Dava.jdbc.library.path"
                    + " to libavajdbc.so, or put it on java.library.path.", t);
        }
    }

    static native long sessionOpen(String licenseFile, String principalToken, String user)
            throws SQLException;

    static native void sessionClose(long session);

    static native String version();

    static native void exec(long session, String sql) throws SQLException;

    static native long select(long session, String sql) throws SQLException;

    static native void resultFree(long result);

    static native int resultNrows(long result);

    static native int resultNcols(long result);

    static native String resultColName(long result, int col);

    static native String resultTable(long result);

    static native int[] resultTypes(long result) throws SQLException;

    /**
     * One page of results as per-column arrays: {@code String[]} for character
     * types, {@code double[]} for DOUBLE/FLOAT/DATETIME, {@code long[]} for
     * every other type.
     */
    static native Object[] resultPage(long result, int offset, int n) throws SQLException;

    static native String[] listTables(long session) throws SQLException;

    static native String[] describeNames(long session, String table) throws SQLException;

    static native int[] describeTypes(long session, String table) throws SQLException;

    static native long prepare(long session, String sql) throws SQLException;

    static native void stmtFree(long stmt);

    static native void bindNull(long stmt, int idx) throws SQLException;

    static native void bindLong(long stmt, int idx, long v) throws SQLException;

    static native void bindDouble(long stmt, int idx, double v) throws SQLException;

    static native void bindString(long stmt, int idx, String v) throws SQLException;

    static native void execStmt(long stmt) throws SQLException;

    static native long selectStmt(long stmt) throws SQLException;

    static native void cancel(long session, String queryId) throws SQLException;

    static native String lastQueryId(long session);
}
