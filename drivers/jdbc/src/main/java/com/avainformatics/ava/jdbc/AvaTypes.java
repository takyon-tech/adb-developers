package com.avainformatics.ava.jdbc;

import java.sql.Timestamp;
import java.sql.Types;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;

/**
 * Mapping between AVA engine type ids and {@link java.sql.Types}.
 *
 * <p>AVA stores DATE as days since the epoch, TIME as milliseconds since
 * midnight, and DATETIME as a double holding days since the epoch with a
 * fractional day. Those conversions live here so every caller agrees on them.
 *
 * <p>DATETIME2 and DATETIME2TZ are a separate, unrelated representation:
 * int64 microseconds since the Unix epoch, matching PostgreSQL timestamp and
 * Arrow timestamp[us]. They share no conversion code with legacy DATETIME.
 */
final class AvaTypes {

    static final long MILLIS_PER_DAY = 86400000L;

    static final long MICROS_PER_SECOND = 1000000L;
    static final long NANOS_PER_MICRO = 1000L;

    /** AVA's int64 NULL sentinel, shared by DATETIME2 and DATETIME2TZ. */
    static final long NULL_LONG = Long.MAX_VALUE;

    private static final DateTimeFormatter ISO_MICROS =
            DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    private AvaTypes() {
    }

    /** JDBC type constant for an AVA type id. */
    static int toSqlType(int avaType) {
        switch (avaType) {
            case AvaNative.T_DOUBLE:
                return Types.DOUBLE;
            case AvaNative.T_FLOAT:
                return Types.REAL;
            case AvaNative.T_INT:
            case AvaNative.T_UINT:
                return Types.INTEGER;
            case AvaNative.T_SHORT:
            case AvaNative.T_USHORT:
                return Types.SMALLINT;
            case AvaNative.T_LONG:
            case AvaNative.T_ULONG:
                return Types.BIGINT;
            case AvaNative.T_CHAR:
                return Types.CHAR;
            case AvaNative.T_VARCHAR:
            case AvaNative.T_TOKEN:
                return Types.VARCHAR;
            case AvaNative.T_DATE:
                return Types.DATE;
            case AvaNative.T_TIME:
                return Types.TIME;
            case AvaNative.T_BOOL:
                return Types.BOOLEAN;
            case AvaNative.T_DATETIME:
            case AvaNative.T_DATETIME2:
                return Types.TIMESTAMP;
            case AvaNative.T_DATETIME2TZ:
                return Types.TIMESTAMP_WITH_TIMEZONE;
            case AvaNative.T_VECTYPE:
                return Types.ARRAY;
            default:
                return Types.OTHER;
        }
    }

    /** AVA type name as reported to metadata callers. */
    static String typeName(int avaType) {
        switch (avaType) {
            case AvaNative.T_DOUBLE:
                return "DOUBLE";
            case AvaNative.T_FLOAT:
                return "FLOAT";
            case AvaNative.T_INT:
                return "INT";
            case AvaNative.T_UINT:
                return "UINT";
            case AvaNative.T_SHORT:
                return "SHORT";
            case AvaNative.T_USHORT:
                return "USHORT";
            case AvaNative.T_LONG:
                return "LONG";
            case AvaNative.T_ULONG:
                return "ULONG";
            case AvaNative.T_CHAR:
                return "CHAR";
            case AvaNative.T_VARCHAR:
                return "VARCHAR";
            case AvaNative.T_DATE:
                return "DATE";
            case AvaNative.T_TIME:
                return "TIME";
            case AvaNative.T_BOOL:
                return "BOOL";
            case AvaNative.T_DATETIME:
                return "DATETIME";
            case AvaNative.T_DATETIME2:
                return "DATETIME2";
            case AvaNative.T_DATETIME2TZ:
                return "DATETIME2TZ";
            case AvaNative.T_TOKEN:
                return "TOKEN";
            case AvaNative.T_VIRTUAL:
                return "VIRTUAL";
            case AvaNative.T_VECTYPE:
                return "VECTOR";
            default:
                return "UNKNOWN";
        }
    }

    /** Java class name a column of this type is returned as. */
    static String javaClassName(int avaType) {
        switch (avaType) {
            case AvaNative.T_DOUBLE:
            case AvaNative.T_FLOAT:
                return "java.lang.Double";
            case AvaNative.T_INT:
            case AvaNative.T_UINT:
                return "java.lang.Integer";
            case AvaNative.T_SHORT:
            case AvaNative.T_USHORT:
                return "java.lang.Short";
            case AvaNative.T_LONG:
            case AvaNative.T_ULONG:
                return "java.lang.Long";
            case AvaNative.T_BOOL:
                return "java.lang.Boolean";
            case AvaNative.T_DATE:
                return "java.sql.Date";
            case AvaNative.T_TIME:
                return "java.sql.Time";
            case AvaNative.T_DATETIME:
            case AvaNative.T_DATETIME2:
            case AvaNative.T_DATETIME2TZ:
                return "java.sql.Timestamp";
            default:
                return "java.lang.String";
        }
    }

    static boolean isStringType(int avaType) {
        return avaType == AvaNative.T_VARCHAR
                || avaType == AvaNative.T_CHAR
                || avaType == AvaNative.T_TOKEN;
    }

    /** True when the native page delivers this type as {@code double[]}. */
    static boolean isDoublePayload(int avaType) {
        return avaType == AvaNative.T_DOUBLE
                || avaType == AvaNative.T_FLOAT
                || avaType == AvaNative.T_DATETIME;
    }

    static boolean isSigned(int avaType) {
        switch (avaType) {
            case AvaNative.T_DOUBLE:
            case AvaNative.T_FLOAT:
            case AvaNative.T_INT:
            case AvaNative.T_SHORT:
            case AvaNative.T_LONG:
            case AvaNative.T_DATETIME2:
            case AvaNative.T_DATETIME2TZ:
                return true;
            default:
                return false;
        }
    }

    /** Display width used for metadata; a hint, not a constraint. */
    static int displaySize(int avaType) {
        switch (avaType) {
            case AvaNative.T_BOOL:
                return 5;
            case AvaNative.T_SHORT:
            case AvaNative.T_USHORT:
                return 6;
            case AvaNative.T_INT:
            case AvaNative.T_UINT:
                return 11;
            case AvaNative.T_LONG:
            case AvaNative.T_ULONG:
                return 20;
            case AvaNative.T_FLOAT:
            case AvaNative.T_DOUBLE:
                return 24;
            case AvaNative.T_DATE:
                return 10;
            case AvaNative.T_TIME:
                return 12;
            case AvaNative.T_DATETIME:
                return 23;
            case AvaNative.T_DATETIME2:
                return 26;
            case AvaNative.T_DATETIME2TZ:
                return 32;
            default:
                return 255;
        }
    }

    /** AVA DATE (days since epoch) to epoch milliseconds, UTC. */
    static long dateToMillis(long days) {
        return days * MILLIS_PER_DAY;
    }

    /** AVA DATETIME (days since epoch, fractional) to epoch milliseconds. */
    static long datetimeToMillis(double days) {
        return Math.round(days * (double) MILLIS_PER_DAY);
    }

    /** True when the column carries int64 microseconds since the Unix epoch. */
    static boolean isMicroTimestamp(int avaType) {
        return avaType == AvaNative.T_DATETIME2
                || avaType == AvaNative.T_DATETIME2TZ;
    }

    /**
     * AVA DATETIME2/DATETIME2TZ microseconds to {@link java.sql.Timestamp},
     * preserving the sub-millisecond digits that a millisecond round trip
     * would discard.
     */
    static Timestamp microsToTimestamp(long micros) {
        // Floor semantics, not truncation: for pre-1970 instants micros is
        // negative and C-style division would round the second towards zero
        // and yield a negative nanos remainder.
        long seconds = Math.floorDiv(micros, MICROS_PER_SECOND);
        long microsOfSecond = Math.floorMod(micros, MICROS_PER_SECOND);
        Timestamp ts = new Timestamp(seconds * 1000L);
        ts.setNanos((int) (microsOfSecond * NANOS_PER_MICRO));
        return ts;
    }

    /** AVA DATETIME2/DATETIME2TZ microseconds as a UTC instant. */
    static Instant microsToInstant(long micros) {
        return Instant.ofEpochSecond(Math.floorDiv(micros, MICROS_PER_SECOND),
                Math.floorMod(micros, MICROS_PER_SECOND) * NANOS_PER_MICRO);
    }

    /** {@link java.sql.Timestamp} back to microseconds since the Unix epoch. */
    static long timestampToMicros(Timestamp ts) {
        // getTime() already carries the millisecond part of getNanos(), so
        // take whole seconds from it and the whole fraction from getNanos().
        long seconds = Math.floorDiv(ts.getTime(), 1000L);
        return seconds * MICROS_PER_SECOND + ts.getNanos() / NANOS_PER_MICRO;
    }

    /**
     * ISO-8601 rendering of a microsecond timestamp: {@code YYYY-MM-DD
     * HH:MM:SS[.ffffff]}, with a {@code +00:00} suffix when the column is
     * DATETIME2TZ and therefore denotes a UTC instant rather than wall clock.
     */
    static String microsToString(long micros, boolean utc) {
        LocalDateTime ldt = LocalDateTime.ofInstant(microsToInstant(micros), ZoneOffset.UTC);
        StringBuilder sb = new StringBuilder(32);
        sb.append(ISO_MICROS.format(ldt));
        long microsOfSecond = Math.floorMod(micros, MICROS_PER_SECOND);
        if (microsOfSecond != 0) {
            sb.append('.');
            String frac = Long.toString(microsOfSecond);
            for (int i = frac.length(); i < 6; i++) {
                sb.append('0');
            }
            sb.append(frac);
        }
        if (utc) {
            sb.append("+00:00");
        }
        return sb.toString();
    }
}
