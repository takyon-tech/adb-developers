package com.avainformatics.ava.jdbc;

import java.sql.Array;
import java.sql.Blob;
import java.sql.CallableStatement;
import java.sql.Clob;
import java.sql.Connection;
import java.sql.DatabaseMetaData;
import java.sql.NClob;
import java.sql.PreparedStatement;
import java.sql.SQLClientInfoException;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.sql.SQLWarning;
import java.sql.SQLXML;
import java.sql.Savepoint;
import java.sql.Statement;
import java.sql.Struct;
import java.util.Collections;
import java.util.Map;
import java.util.Properties;
import java.util.concurrent.Executor;

/**
 * A JDBC connection backed by one AVA engine session.
 *
 * <p>AVA has no multi-statement transaction control at this layer, so the
 * connection is permanently auto-commit. Attempting to disable it raises
 * {@link SQLFeatureNotSupportedException} rather than silently accepting a
 * setting that would not be honoured.
 */
public class AvaConnection implements Connection {

    private final String url;
    private volatile long session;
    private volatile boolean closed;
    private volatile SQLWarning warnings;
    private volatile int networkTimeoutMs;
    private final Properties clientInfo = new Properties();

    AvaConnection(String licenseFile, String url, String principalToken, String user)
            throws SQLException {
        this.url = url;
        this.session = AvaNative.sessionOpen(licenseFile, principalToken, user);
        if (this.session == 0) {
            throw new SQLException("could not open AVA session");
        }
    }

    /** Native session handle; throws once the connection is closed. */
    long session() throws SQLException {
        long s = session;
        if (closed || s == 0) {
            throw new SQLException("connection is closed");
        }
        return s;
    }

    String url() {
        return url;
    }

    @Override
    public Statement createStatement() throws SQLException {
        return new AvaStatement(this);
    }

    @Override
    public PreparedStatement prepareStatement(String sql) throws SQLException {
        return new AvaPreparedStatement(this, sql);
    }

    @Override
    public DatabaseMetaData getMetaData() throws SQLException {
        return new AvaDatabaseMetaData(this);
    }

    @Override
    public synchronized void close() throws SQLException {
        if (closed) {
            return;
        }
        closed = true;
        long s = session;
        session = 0;
        if (s != 0) {
            AvaNative.sessionClose(s);
        }
    }

    @Override
    public boolean isClosed() {
        return closed;
    }

    @Override
    public boolean isValid(int timeout) {
        return !closed && session != 0;
    }

    @Override
    public String nativeSQL(String sql) {
        return sql;
    }

    /** {@inheritDoc} Only {@code true} is accepted; AVA is always auto-commit. */
    @Override
    public void setAutoCommit(boolean autoCommit) throws SQLException {
        if (!autoCommit) {
            throw new SQLFeatureNotSupportedException(
                    "AVA JDBC is always auto-commit; transactions are not supported");
        }
    }

    @Override
    public boolean getAutoCommit() {
        return true;
    }

    @Override
    public void commit() throws SQLException {
        throw new SQLFeatureNotSupportedException("transactions are not supported");
    }

    @Override
    public void rollback() throws SQLException {
        throw new SQLFeatureNotSupportedException("transactions are not supported");
    }

    @Override
    public void setTransactionIsolation(int level) throws SQLException {
        if (level != Connection.TRANSACTION_NONE) {
            throw new SQLFeatureNotSupportedException("transactions are not supported");
        }
    }

    @Override
    public int getTransactionIsolation() {
        return Connection.TRANSACTION_NONE;
    }

    @Override
    public SQLWarning getWarnings() {
        return warnings;
    }

    @Override
    public void clearWarnings() {
        warnings = null;
    }

    void addWarning(SQLWarning w) {
        if (warnings == null) {
            warnings = w;
        } else {
            warnings.setNextWarning(w);
        }
    }

    @Override
    public void setReadOnly(boolean readOnly) throws SQLException {
        if (readOnly) {
            throw new SQLFeatureNotSupportedException(
                    "read-only connections are not supported");
        }
    }

    @Override
    public boolean isReadOnly() {
        return false;
    }

    /** AVA has a single flat namespace, so the catalog is always null. */
    @Override
    public void setCatalog(String catalog) {
        // No catalog concept; silently ignored per JDBC guidance.
    }

    @Override
    public String getCatalog() {
        return null;
    }

    @Override
    public void setSchema(String schema) {
        // No schema concept.
    }

    @Override
    public String getSchema() {
        return null;
    }

    @Override
    public Statement createStatement(int resultSetType, int resultSetConcurrency)
            throws SQLException {
        checkResultSetOptions(resultSetType, resultSetConcurrency);
        return createStatement();
    }

    @Override
    public PreparedStatement prepareStatement(String sql, int resultSetType,
                                              int resultSetConcurrency) throws SQLException {
        checkResultSetOptions(resultSetType, resultSetConcurrency);
        return prepareStatement(sql);
    }

    @Override
    public Statement createStatement(int resultSetType, int resultSetConcurrency,
                                     int resultSetHoldability) throws SQLException {
        checkResultSetOptions(resultSetType, resultSetConcurrency);
        return createStatement();
    }

    @Override
    public PreparedStatement prepareStatement(String sql, int resultSetType,
                                              int resultSetConcurrency,
                                              int resultSetHoldability) throws SQLException {
        checkResultSetOptions(resultSetType, resultSetConcurrency);
        return prepareStatement(sql);
    }

    private static void checkResultSetOptions(int type, int concurrency)
            throws SQLException {
        if (type != java.sql.ResultSet.TYPE_FORWARD_ONLY) {
            throw new SQLFeatureNotSupportedException(
                    "only TYPE_FORWARD_ONLY result sets are supported");
        }
        if (concurrency != java.sql.ResultSet.CONCUR_READ_ONLY) {
            throw new SQLFeatureNotSupportedException(
                    "only CONCUR_READ_ONLY result sets are supported");
        }
    }

    @Override
    public void setHoldability(int holdability) throws SQLException {
        if (holdability != java.sql.ResultSet.CLOSE_CURSORS_AT_COMMIT) {
            throw new SQLFeatureNotSupportedException("holdability is fixed");
        }
    }

    @Override
    public int getHoldability() {
        return java.sql.ResultSet.CLOSE_CURSORS_AT_COMMIT;
    }

    @Override
    public void setNetworkTimeout(Executor executor, int milliseconds) {
        this.networkTimeoutMs = milliseconds;
    }

    @Override
    public int getNetworkTimeout() {
        return networkTimeoutMs;
    }

    @Override
    public void abort(Executor executor) throws SQLException {
        close();
    }

    @Override
    public void setClientInfo(String name, String value) throws SQLClientInfoException {
        if (value == null) {
            clientInfo.remove(name);
        } else {
            clientInfo.setProperty(name, value);
        }
    }

    @Override
    public void setClientInfo(Properties properties) throws SQLClientInfoException {
        clientInfo.clear();
        if (properties != null) {
            clientInfo.putAll(properties);
        }
    }

    @Override
    public String getClientInfo(String name) {
        return clientInfo.getProperty(name);
    }

    @Override
    public Properties getClientInfo() {
        Properties copy = new Properties();
        copy.putAll(clientInfo);
        return copy;
    }

    @Override
    public <T> T unwrap(Class<T> iface) throws SQLException {
        if (iface.isInstance(this)) {
            return iface.cast(this);
        }
        throw new SQLException("not a wrapper for " + iface.getName());
    }

    @Override
    public boolean isWrapperFor(Class<?> iface) {
        return iface.isInstance(this);
    }

    @Override
    public Map<String, Class<?>> getTypeMap() {
        return Collections.emptyMap();
    }

    @Override
    public void setTypeMap(Map<String, Class<?>> map) throws SQLException {
        throw new SQLFeatureNotSupportedException("type maps are not supported");
    }

    // ---- Unsupported JDBC surface. These throw rather than return a stub, so
    // ---- a caller relying on them fails loudly instead of silently wrongly.

    @Override
    public CallableStatement prepareCall(String sql) throws SQLException {
        throw new SQLFeatureNotSupportedException("callable statements are not supported");
    }

    @Override
    public CallableStatement prepareCall(String sql, int t, int c) throws SQLException {
        throw new SQLFeatureNotSupportedException("callable statements are not supported");
    }

    @Override
    public CallableStatement prepareCall(String sql, int t, int c, int h) throws SQLException {
        throw new SQLFeatureNotSupportedException("callable statements are not supported");
    }

    @Override
    public PreparedStatement prepareStatement(String sql, int autoGeneratedKeys)
            throws SQLException {
        if (autoGeneratedKeys == Statement.NO_GENERATED_KEYS) {
            return prepareStatement(sql);
        }
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public PreparedStatement prepareStatement(String sql, int[] columnIndexes)
            throws SQLException {
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public PreparedStatement prepareStatement(String sql, String[] columnNames)
            throws SQLException {
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public Savepoint setSavepoint() throws SQLException {
        throw new SQLFeatureNotSupportedException("savepoints are not supported");
    }

    @Override
    public Savepoint setSavepoint(String name) throws SQLException {
        throw new SQLFeatureNotSupportedException("savepoints are not supported");
    }

    @Override
    public void rollback(Savepoint savepoint) throws SQLException {
        throw new SQLFeatureNotSupportedException("savepoints are not supported");
    }

    @Override
    public void releaseSavepoint(Savepoint savepoint) throws SQLException {
        throw new SQLFeatureNotSupportedException("savepoints are not supported");
    }

    @Override
    public Clob createClob() throws SQLException {
        throw new SQLFeatureNotSupportedException("CLOB is not supported");
    }

    @Override
    public Blob createBlob() throws SQLException {
        throw new SQLFeatureNotSupportedException("BLOB is not supported");
    }

    @Override
    public NClob createNClob() throws SQLException {
        throw new SQLFeatureNotSupportedException("NCLOB is not supported");
    }

    @Override
    public SQLXML createSQLXML() throws SQLException {
        throw new SQLFeatureNotSupportedException("SQLXML is not supported");
    }

    @Override
    public Array createArrayOf(String typeName, Object[] elements) throws SQLException {
        throw new SQLFeatureNotSupportedException("ARRAY is not supported");
    }

    @Override
    public Struct createStruct(String typeName, Object[] attributes) throws SQLException {
        throw new SQLFeatureNotSupportedException("STRUCT is not supported");
    }
}
