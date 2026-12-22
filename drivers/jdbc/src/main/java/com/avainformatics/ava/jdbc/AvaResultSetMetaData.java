package com.avainformatics.ava.jdbc;

import java.sql.ResultSetMetaData;
import java.sql.SQLException;

/** Column metadata for an {@link AvaResultSet}. */
public class AvaResultSetMetaData implements ResultSetMetaData {

    private final AvaResultSet rs;

    AvaResultSetMetaData(AvaResultSet rs) {
        this.rs = rs;
    }

    private void check(int column) throws SQLException {
        if (column < 1 || column > rs.columnCount()) {
            throw new SQLException("column index out of range: " + column);
        }
    }

    @Override
    public int getColumnCount() {
        return rs.columnCount();
    }

    @Override
    public String getColumnName(int column) throws SQLException {
        check(column);
        return rs.columnName(column);
    }

    @Override
    public String getColumnLabel(int column) throws SQLException {
        return getColumnName(column);
    }

    @Override
    public int getColumnType(int column) throws SQLException {
        check(column);
        return AvaTypes.toSqlType(rs.columnAvaType(column));
    }

    @Override
    public String getColumnTypeName(int column) throws SQLException {
        check(column);
        return AvaTypes.typeName(rs.columnAvaType(column));
    }

    @Override
    public String getColumnClassName(int column) throws SQLException {
        check(column);
        return AvaTypes.javaClassName(rs.columnAvaType(column));
    }

    @Override
    public int getColumnDisplaySize(int column) throws SQLException {
        check(column);
        return AvaTypes.displaySize(rs.columnAvaType(column));
    }

    @Override
    public boolean isSigned(int column) throws SQLException {
        check(column);
        return AvaTypes.isSigned(rs.columnAvaType(column));
    }

    /**
     * {@inheritDoc}
     *
     * <p>AVA does not track column nullability, so this reports
     * {@code columnNullableUnknown} rather than guessing.
     */
    @Override
    public int isNullable(int column) throws SQLException {
        check(column);
        return columnNullableUnknown;
    }

    @Override
    public int getPrecision(int column) throws SQLException {
        check(column);
        int t = rs.columnAvaType(column);
        if (t == AvaNative.T_DOUBLE) {
            return 15;
        }
        if (t == AvaNative.T_FLOAT) {
            return 7;
        }
        return AvaTypes.displaySize(t);
    }

    @Override
    public int getScale(int column) throws SQLException {
        check(column);
        return 0;
    }

    @Override
    public String getTableName(int column) throws SQLException {
        check(column);
        return "";
    }

    @Override
    public String getSchemaName(int column) throws SQLException {
        check(column);
        return "";
    }

    @Override
    public String getCatalogName(int column) throws SQLException {
        check(column);
        return "";
    }

    @Override
    public boolean isAutoIncrement(int column) throws SQLException {
        check(column);
        return false;
    }

    @Override
    public boolean isCaseSensitive(int column) throws SQLException {
        check(column);
        return AvaTypes.isStringType(rs.columnAvaType(column));
    }

    @Override
    public boolean isSearchable(int column) throws SQLException {
        check(column);
        return true;
    }

    @Override
    public boolean isCurrency(int column) throws SQLException {
        check(column);
        return false;
    }

    @Override
    public boolean isReadOnly(int column) throws SQLException {
        check(column);
        return true;
    }

    @Override
    public boolean isWritable(int column) throws SQLException {
        check(column);
        return false;
    }

    @Override
    public boolean isDefinitelyWritable(int column) throws SQLException {
        check(column);
        return false;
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
}
