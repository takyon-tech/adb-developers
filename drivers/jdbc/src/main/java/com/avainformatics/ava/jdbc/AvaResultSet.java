package com.avainformatics.ava.jdbc;

import java.io.InputStream;
import java.io.Reader;
import java.math.BigDecimal;
import java.net.URL;
import java.sql.Array;
import java.sql.Blob;
import java.sql.Clob;
import java.sql.Date;
import java.sql.NClob;
import java.sql.Ref;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.RowId;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.sql.SQLWarning;
import java.sql.SQLXML;
import java.sql.Statement;
import java.sql.Time;
import java.sql.Timestamp;
import java.util.Calendar;
import java.util.HashMap;
import java.util.Map;

/**
 * Forward-only, read-only result set over an AVA result handle.
 *
 * <p>Rows are fetched from the engine one page at a time; the page size follows
 * the owning statement's fetch size. Column data arrives as per-column arrays,
 * which is why access is by column rather than by row.
 */
public class AvaResultSet implements ResultSet {

    private static final int DEFAULT_PAGE = 1024;

    private final AvaStatement owner;
    private final long result;
    private final int ncols;
    private final int nrows;
    private final String[] colNames;
    private final int[] colTypes;
    private final Map<String, Integer> nameIndex;

    private Object[] page;
    private int pageStart = -1;
    private int pageRows;
    private int pageSize;

    /** 1-based cursor; 0 = before first, nrows+1 = after last. */
    private int cursor;
    private boolean lastWasNull;
    private boolean closed;
    private SQLWarning warnings;

    AvaResultSet(AvaStatement owner, long result, int fetchSize) throws SQLException {
        this.owner = owner;
        this.result = result;
        this.pageSize = fetchSize > 0 ? fetchSize : DEFAULT_PAGE;
        this.nrows = AvaNative.resultNrows(result);
        this.ncols = AvaNative.resultNcols(result);
        this.colNames = new String[ncols];
        for (int i = 0; i < ncols; i++) {
            colNames[i] = AvaNative.resultColName(result, i);
        }
        int[] types = AvaNative.resultTypes(result);
        this.colTypes = types != null ? types : new int[ncols];
        this.nameIndex = new HashMap<String, Integer>();
        // First occurrence wins, matching JDBC's findColumn contract.
        for (int i = ncols - 1; i >= 0; i--) {
            if (colNames[i] != null) {
                nameIndex.put(colNames[i].toUpperCase(java.util.Locale.ROOT), i + 1);
            }
        }
    }

    int columnCount() {
        return ncols;
    }

    String columnName(int oneBased) {
        return colNames[oneBased - 1];
    }

    int columnAvaType(int oneBased) {
        return colTypes[oneBased - 1];
    }

    @Override
    public boolean next() throws SQLException {
        checkOpen();
        if (cursor > nrows) {
            return false;
        }
        cursor++;
        return cursor <= nrows;
    }

    @Override
    public void close() throws SQLException {
        if (closed) {
            return;
        }
        closed = true;
        page = null;
        AvaNative.resultFree(result);
        if (owner != null) {
            owner.resultClosed(this);
        }
    }

    @Override
    public boolean isClosed() {
        return closed;
    }

    private void checkOpen() throws SQLException {
        if (closed) {
            throw new SQLException("result set is closed");
        }
    }

    /** Ensures the current row is loaded, returning its offset within the page. */
    private int rowInPage() throws SQLException {
        checkOpen();
        if (cursor < 1 || cursor > nrows) {
            throw new SQLException("no current row; call next() first");
        }
        int zero = cursor - 1;
        if (page == null || zero < pageStart || zero >= pageStart + pageRows) {
            int start = (zero / pageSize) * pageSize;
            int want = Math.min(pageSize, nrows - start);
            page = AvaNative.resultPage(result, start, want);
            pageStart = start;
            pageRows = want;
        }
        return zero - pageStart;
    }

    private Object column(int oneBased) throws SQLException {
        if (oneBased < 1 || oneBased > ncols) {
            throw new SQLException("column index out of range: " + oneBased);
        }
        int row = rowInPage();
        Object col = page[oneBased - 1];
        if (col == null) {
            lastWasNull = true;
            return null;
        }
        if (col instanceof String[]) {
            String v = ((String[]) col)[row];
            lastWasNull = v == null;
            return v;
        }
        if (col instanceof double[]) {
            double v = ((double[]) col)[row];
            // AVA represents NULL in floating columns as NaN.
            lastWasNull = Double.isNaN(v);
            return Double.valueOf(v);
        }
        long v = ((long[]) col)[row];
        // Only the DATETIME2 family carries a NULL sentinel in an int64 page;
        // for plain integer columns Long.MAX_VALUE is an ordinary value.
        lastWasNull = v == AvaTypes.NULL_LONG
                && AvaTypes.isMicroTimestamp(colTypes[oneBased - 1]);
        return lastWasNull ? null : Long.valueOf(v);
    }

    @Override
    public boolean wasNull() {
        return lastWasNull;
    }

    @Override
    public String getString(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return null;
        }
        int t = colTypes[columnIndex - 1];
        if (o instanceof String) {
            return (String) o;
        }
        if (t == AvaNative.T_BOOL) {
            return ((Long) o).longValue() != 0 ? "true" : "false";
        }
        if (t == AvaNative.T_DATE) {
            Date d = getDate(columnIndex);
            return d == null ? null : d.toString();
        }
        if (t == AvaNative.T_TIME) {
            Time tm = getTime(columnIndex);
            return tm == null ? null : tm.toString();
        }
        if (t == AvaNative.T_DATETIME) {
            Timestamp ts = getTimestamp(columnIndex);
            return ts == null ? null : ts.toString();
        }
        if (AvaTypes.isMicroTimestamp(t) && o instanceof Long) {
            return AvaTypes.microsToString(((Long) o).longValue(),
                    t == AvaNative.T_DATETIME2TZ);
        }
        return o.toString();
    }

    @Override
    public boolean getBoolean(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return false;
        }
        if (o instanceof Long) {
            return ((Long) o).longValue() != 0;
        }
        if (o instanceof Double) {
            return ((Double) o).doubleValue() != 0.0;
        }
        String s = ((String) o).trim();
        return "true".equalsIgnoreCase(s) || "t".equalsIgnoreCase(s) || "1".equals(s);
    }

    @Override
    public byte getByte(int columnIndex) throws SQLException {
        return (byte) getLong(columnIndex);
    }

    @Override
    public short getShort(int columnIndex) throws SQLException {
        return (short) getLong(columnIndex);
    }

    @Override
    public int getInt(int columnIndex) throws SQLException {
        return (int) getLong(columnIndex);
    }

    @Override
    public long getLong(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return 0L;
        }
        if (o instanceof Long) {
            return ((Long) o).longValue();
        }
        if (o instanceof Double) {
            double d = ((Double) o).doubleValue();
            return Double.isNaN(d) ? 0L : (long) d;
        }
        try {
            return Long.parseLong(((String) o).trim());
        } catch (NumberFormatException e) {
            throw new SQLException("value is not an integer: " + o, e);
        }
    }

    @Override
    public float getFloat(int columnIndex) throws SQLException {
        return (float) getDouble(columnIndex);
    }

    @Override
    public double getDouble(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return 0.0;
        }
        if (o instanceof Double) {
            return ((Double) o).doubleValue();
        }
        if (o instanceof Long) {
            return ((Long) o).doubleValue();
        }
        try {
            return Double.parseDouble(((String) o).trim());
        } catch (NumberFormatException e) {
            throw new SQLException("value is not a number: " + o, e);
        }
    }

    @Override
    public BigDecimal getBigDecimal(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return null;
        }
        if (o instanceof Double) {
            double d = ((Double) o).doubleValue();
            return Double.isNaN(d) ? null : BigDecimal.valueOf(d);
        }
        if (o instanceof Long) {
            return BigDecimal.valueOf(((Long) o).longValue());
        }
        try {
            return new BigDecimal(((String) o).trim());
        } catch (NumberFormatException e) {
            throw new SQLException("value is not a decimal: " + o, e);
        }
    }

    @Override
    @Deprecated
    public BigDecimal getBigDecimal(int columnIndex, int scale) throws SQLException {
        BigDecimal d = getBigDecimal(columnIndex);
        return d == null ? null : d.setScale(scale, java.math.RoundingMode.HALF_UP);
    }

    @Override
    public Date getDate(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return null;
        }
        int t = colTypes[columnIndex - 1];
        if (t == AvaNative.T_DATE && o instanceof Long) {
            return new Date(AvaTypes.dateToMillis(((Long) o).longValue()));
        }
        if (t == AvaNative.T_DATETIME && o instanceof Double) {
            return new Date(AvaTypes.datetimeToMillis(((Double) o).doubleValue()));
        }
        if (AvaTypes.isMicroTimestamp(t) && o instanceof Long) {
            return new Date(AvaTypes.microsToTimestamp(((Long) o).longValue()).getTime());
        }
        if (o instanceof String) {
            try {
                return Date.valueOf(((String) o).trim());
            } catch (IllegalArgumentException e) {
                throw new SQLException("value is not a date: " + o, e);
            }
        }
        throw new SQLException("column " + columnIndex + " is not a date");
    }

    @Override
    public Time getTime(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return null;
        }
        int t = colTypes[columnIndex - 1];
        if (t == AvaNative.T_TIME && o instanceof Long) {
            return new Time(((Long) o).longValue());
        }
        if (t == AvaNative.T_DATETIME && o instanceof Double) {
            long ms = AvaTypes.datetimeToMillis(((Double) o).doubleValue());
            return new Time(ms % AvaTypes.MILLIS_PER_DAY);
        }
        if (AvaTypes.isMicroTimestamp(t) && o instanceof Long) {
            long ms = AvaTypes.microsToTimestamp(((Long) o).longValue()).getTime();
            return new Time(Math.floorMod(ms, AvaTypes.MILLIS_PER_DAY));
        }
        if (o instanceof String) {
            try {
                return Time.valueOf(((String) o).trim());
            } catch (IllegalArgumentException e) {
                throw new SQLException("value is not a time: " + o, e);
            }
        }
        throw new SQLException("column " + columnIndex + " is not a time");
    }

    @Override
    public Timestamp getTimestamp(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return null;
        }
        int t = colTypes[columnIndex - 1];
        if (t == AvaNative.T_DATETIME && o instanceof Double) {
            double d = ((Double) o).doubleValue();
            return Double.isNaN(d) ? null
                    : new Timestamp(AvaTypes.datetimeToMillis(d));
        }
        if (AvaTypes.isMicroTimestamp(t) && o instanceof Long) {
            return AvaTypes.microsToTimestamp(((Long) o).longValue());
        }
        if (t == AvaNative.T_DATE && o instanceof Long) {
            return new Timestamp(AvaTypes.dateToMillis(((Long) o).longValue()));
        }
        if (o instanceof String) {
            try {
                return Timestamp.valueOf(((String) o).trim());
            } catch (IllegalArgumentException e) {
                throw new SQLException("value is not a timestamp: " + o, e);
            }
        }
        throw new SQLException("column " + columnIndex + " is not a timestamp");
    }

    @Override
    public Object getObject(int columnIndex) throws SQLException {
        Object o = column(columnIndex);
        if (o == null) {
            return null;
        }
        int t = colTypes[columnIndex - 1];
        switch (t) {
            case AvaNative.T_BOOL:
                return Boolean.valueOf(((Long) o).longValue() != 0);
            case AvaNative.T_SHORT:
            case AvaNative.T_USHORT:
                return Short.valueOf((short) ((Long) o).longValue());
            case AvaNative.T_INT:
            case AvaNative.T_UINT:
                return Integer.valueOf((int) ((Long) o).longValue());
            case AvaNative.T_DATE:
                return getDate(columnIndex);
            case AvaNative.T_TIME:
                return getTime(columnIndex);
            case AvaNative.T_DATETIME:
            case AvaNative.T_DATETIME2:
            case AvaNative.T_DATETIME2TZ:
                return getTimestamp(columnIndex);
            default:
                return o;
        }
    }

    @Override
    public <T> T getObject(int columnIndex, Class<T> type) throws SQLException {
        if (type == null) {
            throw new SQLException("type must not be null");
        }
        Object v;
        if (type == String.class) {
            v = getString(columnIndex);
        } else if (type == Boolean.class) {
            v = Boolean.valueOf(getBoolean(columnIndex));
        } else if (type == Integer.class) {
            v = Integer.valueOf(getInt(columnIndex));
        } else if (type == Long.class) {
            v = Long.valueOf(getLong(columnIndex));
        } else if (type == Short.class) {
            v = Short.valueOf(getShort(columnIndex));
        } else if (type == Double.class) {
            v = Double.valueOf(getDouble(columnIndex));
        } else if (type == Float.class) {
            v = Float.valueOf(getFloat(columnIndex));
        } else if (type == BigDecimal.class) {
            v = getBigDecimal(columnIndex);
        } else if (type == Date.class) {
            v = getDate(columnIndex);
        } else if (type == Time.class) {
            v = getTime(columnIndex);
        } else if (type == Timestamp.class) {
            v = getTimestamp(columnIndex);
        } else {
            throw new SQLFeatureNotSupportedException(
                    "conversion to " + type.getName() + " is not supported");
        }
        if (v == null || lastWasNull) {
            return null;
        }
        return type.cast(v);
    }

    @Override
    public int findColumn(String columnLabel) throws SQLException {
        if (columnLabel == null) {
            throw new SQLException("column label must not be null");
        }
        Integer idx = nameIndex.get(columnLabel.toUpperCase(java.util.Locale.ROOT));
        if (idx == null) {
            throw new SQLException("no such column: " + columnLabel);
        }
        return idx.intValue();
    }

    @Override
    public ResultSetMetaData getMetaData() throws SQLException {
        checkOpen();
        return new AvaResultSetMetaData(this);
    }

    @Override
    public Statement getStatement() {
        return owner;
    }

    @Override
    public int getType() {
        return ResultSet.TYPE_FORWARD_ONLY;
    }

    @Override
    public int getConcurrency() {
        return ResultSet.CONCUR_READ_ONLY;
    }

    @Override
    public int getFetchDirection() {
        return ResultSet.FETCH_FORWARD;
    }

    @Override
    public void setFetchDirection(int direction) throws SQLException {
        if (direction != ResultSet.FETCH_FORWARD) {
            throw new SQLFeatureNotSupportedException("only FETCH_FORWARD is supported");
        }
    }

    @Override
    public int getFetchSize() {
        return pageSize;
    }

    @Override
    public void setFetchSize(int rows) throws SQLException {
        if (rows < 0) {
            throw new SQLException("fetch size must not be negative");
        }
        if (rows > 0) {
            pageSize = rows;
            page = null;
            pageStart = -1;
            pageRows = 0;
        }
    }

    @Override
    public boolean isBeforeFirst() {
        return cursor == 0 && nrows > 0;
    }

    @Override
    public boolean isAfterLast() {
        return cursor > nrows && nrows > 0;
    }

    @Override
    public boolean isFirst() {
        return cursor == 1;
    }

    @Override
    public boolean isLast() {
        return cursor == nrows && nrows > 0;
    }

    @Override
    public int getRow() {
        return cursor >= 1 && cursor <= nrows ? cursor : 0;
    }

    @Override
    public SQLWarning getWarnings() {
        return warnings;
    }

    @Override
    public void clearWarnings() {
        warnings = null;
    }

    @Override
    public String getCursorName() throws SQLException {
        throw new SQLFeatureNotSupportedException("named cursors are not supported");
    }

    @Override
    public int getHoldability() {
        return ResultSet.CLOSE_CURSORS_AT_COMMIT;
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

    // ---- Label-addressed getters delegate to the index form.

    @Override
    public String getString(String c) throws SQLException {
        return getString(findColumn(c));
    }

    @Override
    public boolean getBoolean(String c) throws SQLException {
        return getBoolean(findColumn(c));
    }

    @Override
    public byte getByte(String c) throws SQLException {
        return getByte(findColumn(c));
    }

    @Override
    public short getShort(String c) throws SQLException {
        return getShort(findColumn(c));
    }

    @Override
    public int getInt(String c) throws SQLException {
        return getInt(findColumn(c));
    }

    @Override
    public long getLong(String c) throws SQLException {
        return getLong(findColumn(c));
    }

    @Override
    public float getFloat(String c) throws SQLException {
        return getFloat(findColumn(c));
    }

    @Override
    public double getDouble(String c) throws SQLException {
        return getDouble(findColumn(c));
    }

    @Override
    public BigDecimal getBigDecimal(String c) throws SQLException {
        return getBigDecimal(findColumn(c));
    }

    @Override
    @Deprecated
    public BigDecimal getBigDecimal(String c, int scale) throws SQLException {
        return getBigDecimal(findColumn(c), scale);
    }

    @Override
    public Date getDate(String c) throws SQLException {
        return getDate(findColumn(c));
    }

    @Override
    public Time getTime(String c) throws SQLException {
        return getTime(findColumn(c));
    }

    @Override
    public Timestamp getTimestamp(String c) throws SQLException {
        return getTimestamp(findColumn(c));
    }

    @Override
    public Object getObject(String c) throws SQLException {
        return getObject(findColumn(c));
    }

    @Override
    public <T> T getObject(String c, Class<T> type) throws SQLException {
        return getObject(findColumn(c), type);
    }

    @Override
    public Date getDate(int columnIndex, Calendar cal) throws SQLException {
        return getDate(columnIndex);
    }

    @Override
    public Date getDate(String c, Calendar cal) throws SQLException {
        return getDate(findColumn(c));
    }

    @Override
    public Time getTime(int columnIndex, Calendar cal) throws SQLException {
        return getTime(columnIndex);
    }

    @Override
    public Time getTime(String c, Calendar cal) throws SQLException {
        return getTime(findColumn(c));
    }

    @Override
    public Timestamp getTimestamp(int columnIndex, Calendar cal) throws SQLException {
        return getTimestamp(columnIndex);
    }

    @Override
    public Timestamp getTimestamp(String c, Calendar cal) throws SQLException {
        return getTimestamp(findColumn(c));
    }

    @Override
    public byte[] getBytes(int columnIndex) throws SQLException {
        throw new SQLFeatureNotSupportedException("binary columns are not supported");
    }

    @Override
    public byte[] getBytes(String c) throws SQLException {
        throw new SQLFeatureNotSupportedException("binary columns are not supported");
    }

    // ---- Scrolling: forward-only.

    private static SQLException forwardOnly() {
        return new SQLException("result set is forward-only");
    }

    @Override
    public void beforeFirst() throws SQLException {
        throw forwardOnly();
    }

    @Override
    public void afterLast() throws SQLException {
        throw forwardOnly();
    }

    @Override
    public boolean first() throws SQLException {
        throw forwardOnly();
    }

    @Override
    public boolean last() throws SQLException {
        throw forwardOnly();
    }

    @Override
    public boolean absolute(int row) throws SQLException {
        throw forwardOnly();
    }

    @Override
    public boolean relative(int rows) throws SQLException {
        throw forwardOnly();
    }

    @Override
    public boolean previous() throws SQLException {
        throw forwardOnly();
    }

    // ---- Updates: read-only.

    private static SQLException readOnly() {
        return new SQLFeatureNotSupportedException("result set is read-only");
    }

    @Override
    public boolean rowUpdated() throws SQLException {
        throw readOnly();
    }

    @Override
    public boolean rowInserted() throws SQLException {
        throw readOnly();
    }

    @Override
    public boolean rowDeleted() throws SQLException {
        throw readOnly();
    }

    @Override
    public void insertRow() throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateRow() throws SQLException {
        throw readOnly();
    }

    @Override
    public void deleteRow() throws SQLException {
        throw readOnly();
    }

    @Override
    public void refreshRow() throws SQLException {
        throw readOnly();
    }

    @Override
    public void cancelRowUpdates() throws SQLException {
        throw readOnly();
    }

    @Override
    public void moveToInsertRow() throws SQLException {
        throw readOnly();
    }

    @Override
    public void moveToCurrentRow() throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNull(int c) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBoolean(int c, boolean v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateByte(int c, byte v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateShort(int c, short v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateInt(int c, int v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateLong(int c, long v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateFloat(int c, float v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateDouble(int c, double v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBigDecimal(int c, BigDecimal v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateString(int c, String v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBytes(int c, byte[] v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateDate(int c, Date v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateTime(int c, Time v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateTimestamp(int c, Timestamp v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateAsciiStream(int c, InputStream x, int l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBinaryStream(int c, InputStream x, int l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateCharacterStream(int c, Reader x, int l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateObject(int c, Object v, int scale) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateObject(int c, Object v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNull(String c) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBoolean(String c, boolean v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateByte(String c, byte v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateShort(String c, short v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateInt(String c, int v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateLong(String c, long v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateFloat(String c, float v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateDouble(String c, double v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBigDecimal(String c, BigDecimal v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateString(String c, String v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBytes(String c, byte[] v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateDate(String c, Date v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateTime(String c, Time v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateTimestamp(String c, Timestamp v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateAsciiStream(String c, InputStream x, int l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBinaryStream(String c, InputStream x, int l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateCharacterStream(String c, Reader r, int l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateObject(String c, Object v, int scale) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateObject(String c, Object v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateRef(int c, Ref v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateRef(String c, Ref v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBlob(int c, Blob v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBlob(String c, Blob v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateClob(int c, Clob v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateClob(String c, Clob v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateArray(int c, Array v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateArray(String c, Array v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateRowId(int c, RowId v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateRowId(String c, RowId v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNString(int c, String v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNString(String c, String v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNClob(int c, NClob v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNClob(String c, NClob v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateSQLXML(int c, SQLXML v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateSQLXML(String c, SQLXML v) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNCharacterStream(int c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNCharacterStream(String c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateAsciiStream(int c, InputStream x, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBinaryStream(int c, InputStream x, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateCharacterStream(int c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateAsciiStream(String c, InputStream x, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBinaryStream(String c, InputStream x, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateCharacterStream(String c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBlob(int c, InputStream x, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBlob(String c, InputStream x, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateClob(int c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateClob(String c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNClob(int c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNClob(String c, Reader r, long l) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNCharacterStream(int c, Reader r) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNCharacterStream(String c, Reader r) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateAsciiStream(int c, InputStream x) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBinaryStream(int c, InputStream x) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateCharacterStream(int c, Reader r) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateAsciiStream(String c, InputStream x) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBinaryStream(String c, InputStream x) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateCharacterStream(String c, Reader r) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBlob(int c, InputStream x) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateBlob(String c, InputStream x) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateClob(int c, Reader r) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateClob(String c, Reader r) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNClob(int c, Reader r) throws SQLException {
        throw readOnly();
    }

    @Override
    public void updateNClob(String c, Reader r) throws SQLException {
        throw readOnly();
    }

    // ---- Unsupported reader/LOB accessors.

    private static SQLException unsupported(String what) {
        return new SQLFeatureNotSupportedException(what + " is not supported");
    }

    @Override
    public InputStream getAsciiStream(int c) throws SQLException {
        throw unsupported("ascii streams");
    }

    @Override
    public InputStream getAsciiStream(String c) throws SQLException {
        throw unsupported("ascii streams");
    }

    @Override
    @Deprecated
    public InputStream getUnicodeStream(int c) throws SQLException {
        throw unsupported("unicode streams");
    }

    @Override
    @Deprecated
    public InputStream getUnicodeStream(String c) throws SQLException {
        throw unsupported("unicode streams");
    }

    @Override
    public InputStream getBinaryStream(int c) throws SQLException {
        throw unsupported("binary streams");
    }

    @Override
    public InputStream getBinaryStream(String c) throws SQLException {
        throw unsupported("binary streams");
    }

    @Override
    public Reader getCharacterStream(int c) throws SQLException {
        throw unsupported("character streams");
    }

    @Override
    public Reader getCharacterStream(String c) throws SQLException {
        throw unsupported("character streams");
    }

    @Override
    public Reader getNCharacterStream(int c) throws SQLException {
        throw unsupported("character streams");
    }

    @Override
    public Reader getNCharacterStream(String c) throws SQLException {
        throw unsupported("character streams");
    }

    @Override
    public String getNString(int c) throws SQLException {
        return getString(c);
    }

    @Override
    public String getNString(String c) throws SQLException {
        return getString(c);
    }

    @Override
    public Object getObject(int c, Map<String, Class<?>> map) throws SQLException {
        throw unsupported("type maps");
    }

    @Override
    public Object getObject(String c, Map<String, Class<?>> map) throws SQLException {
        throw unsupported("type maps");
    }

    @Override
    public Ref getRef(int c) throws SQLException {
        throw unsupported("REF");
    }

    @Override
    public Ref getRef(String c) throws SQLException {
        throw unsupported("REF");
    }

    @Override
    public Blob getBlob(int c) throws SQLException {
        throw unsupported("BLOB");
    }

    @Override
    public Blob getBlob(String c) throws SQLException {
        throw unsupported("BLOB");
    }

    @Override
    public Clob getClob(int c) throws SQLException {
        throw unsupported("CLOB");
    }

    @Override
    public Clob getClob(String c) throws SQLException {
        throw unsupported("CLOB");
    }

    @Override
    public NClob getNClob(int c) throws SQLException {
        throw unsupported("NCLOB");
    }

    @Override
    public NClob getNClob(String c) throws SQLException {
        throw unsupported("NCLOB");
    }

    @Override
    public Array getArray(int c) throws SQLException {
        throw unsupported("ARRAY");
    }

    @Override
    public Array getArray(String c) throws SQLException {
        throw unsupported("ARRAY");
    }

    @Override
    public URL getURL(int c) throws SQLException {
        throw unsupported("DATALINK");
    }

    @Override
    public URL getURL(String c) throws SQLException {
        throw unsupported("DATALINK");
    }

    @Override
    public RowId getRowId(int c) throws SQLException {
        throw unsupported("ROWID");
    }

    @Override
    public RowId getRowId(String c) throws SQLException {
        throw unsupported("ROWID");
    }

    @Override
    public SQLXML getSQLXML(int c) throws SQLException {
        throw unsupported("SQLXML");
    }

    @Override
    public SQLXML getSQLXML(String c) throws SQLException {
        throw unsupported("SQLXML");
    }
}
