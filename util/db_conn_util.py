"""Connection class: one static SQL Server connection shared by the application."""
import pyodbc

from exception import DatabaseConnectionException
from util.property_util import PropertyUtil


class DBConnUtil:
    _connection: pyodbc.Connection | None = None

    @staticmethod
    def get_connection() -> pyodbc.Connection:
        """Return the static connection, creating it from the property reader's string on first use."""
        if DBConnUtil._connection is None:
            connection_string = PropertyUtil.get_property_string()
            try:
                # autocommit off: the service commits or rolls back each operation explicitly
                DBConnUtil._connection = pyodbc.connect(connection_string, autocommit=False, timeout=10)
            except pyodbc.Error as ex:
                raise DatabaseConnectionException(f"Could not connect to SQL Server: {ex.args[-1]}") from ex
        return DBConnUtil._connection

    @staticmethod
    def close_connection() -> None:
        if DBConnUtil._connection is not None:
            try:
                DBConnUtil._connection.close()
            except pyodbc.Error:
                pass
            DBConnUtil._connection = None
