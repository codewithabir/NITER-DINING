"""
Configure PyMySQL as a transparent fallback if native mysqlclient is unavailable.
"""
try:
    import MySQLdb  # noqa: F401
except ImportError:
    try:
        import pymysql

        pymysql.install_as_MySQLdb()
    except ImportError:
        pass
