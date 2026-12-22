package com.avainformatics.ava.jdbc;

import java.sql.Connection;
import java.sql.Driver;
import java.sql.DriverManager;
import java.sql.DriverPropertyInfo;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.util.Properties;
import java.util.logging.Logger;

/**
 * JDBC driver for AVA DB.
 *
 * <p>AVA is an in-process engine, so a connection is a local engine session
 * rather than a network endpoint. The URL is {@code jdbc:ava:local}, optionally
 * followed by {@code ?license=/path/to/ava.license}.
 */
public class AvaDriver implements Driver {

    /** URL prefix this driver accepts. */
    public static final String URL_PREFIX = "jdbc:ava:";

    /** Connection property naming the license file. */
    public static final String PROP_LICENSE = "license";

    /** Principal token. Prefer {@link #PROP_PASSWORD}; tools mask that one. */
    public static final String PROP_PRINCIPAL_TOKEN = "principalToken";

    /** Principal token. BI tools mask this property in their logs. */
    public static final String PROP_PASSWORD = "password";

    /** Subject. Must match the token when it is set. */
    public static final String PROP_USER = "user";

    static final int VERSION_MAJOR = 1;
    static final int VERSION_MINOR = 0;

    static {
        try {
            DriverManager.registerDriver(new AvaDriver());
        } catch (SQLException e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    @Override
    public Connection connect(String url, Properties info) throws SQLException {
        if (!acceptsURL(url)) {
            // The contract is to return null, not throw, so DriverManager can
            // go on to try the next registered driver.
            return null;
        }
        Properties merged = info == null ? new Properties() : new Properties(info);
        parseQuery(url, merged);
        String license = merged.getProperty(PROP_LICENSE);
        String token = merged.getProperty(PROP_PRINCIPAL_TOKEN);
        if (token == null || token.isEmpty()) {
            token = merged.getProperty(PROP_PASSWORD);
        }
        String user = merged.getProperty(PROP_USER);
        AvaNative.ensureLoaded();
        return new AvaConnection(license, url, token, user);
    }

    @Override
    public boolean acceptsURL(String url) {
        return url != null && url.startsWith(URL_PREFIX);
    }

    /** Pulls {@code ?k=v&k2=v2} off the URL into {@code into}. */
    private static void parseQuery(String url, Properties into) {
        int q = url.indexOf('?');
        if (q < 0 || q == url.length() - 1) {
            return;
        }
        String[] pairs = url.substring(q + 1).split("&");
        for (String pair : pairs) {
            if (pair.isEmpty()) {
                continue;
            }
            int eq = pair.indexOf('=');
            if (eq > 0) {
                into.setProperty(pair.substring(0, eq), pair.substring(eq + 1));
            } else {
                into.setProperty(pair, "");
            }
        }
    }

    @Override
    public DriverPropertyInfo[] getPropertyInfo(String url, Properties info) {
        DriverPropertyInfo license = new DriverPropertyInfo(PROP_LICENSE,
                info == null ? null : info.getProperty(PROP_LICENSE));
        license.description = "Path to ava.license; engine default is used when unset";
        license.required = false;
        DriverPropertyInfo password = new DriverPropertyInfo(PROP_PASSWORD,
                info == null ? null : info.getProperty(PROP_PASSWORD));
        password.description = "Principal token. Pass it here so a BI tool masks it";
        password.required = false;
        DriverPropertyInfo principal = new DriverPropertyInfo(PROP_PRINCIPAL_TOKEN,
                info == null ? null : info.getProperty(PROP_PRINCIPAL_TOKEN));
        principal.description = "Principal token, used only when password is absent";
        principal.required = false;
        DriverPropertyInfo user = new DriverPropertyInfo(PROP_USER,
                info == null ? null : info.getProperty(PROP_USER));
        user.description = "Subject; must match the token when set";
        user.required = false;
        return new DriverPropertyInfo[] {license, password, principal, user};
    }

    @Override
    public int getMajorVersion() {
        return VERSION_MAJOR;
    }

    @Override
    public int getMinorVersion() {
        return VERSION_MINOR;
    }

    /** {@inheritDoc} AVA is not SQL-92 entry-level conformant. */
    @Override
    public boolean jdbcCompliant() {
        return false;
    }

    @Override
    public Logger getParentLogger() throws SQLFeatureNotSupportedException {
        throw new SQLFeatureNotSupportedException("java.util.logging is not used");
    }
}
