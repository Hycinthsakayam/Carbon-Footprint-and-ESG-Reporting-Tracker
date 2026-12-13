"""Property reader: reads the settings file and builds connection strings.

The settings file defaults to config.ini in the project root. Set the environment
variable ESG_CONFIG_FILE to use another file (the unit tests do this).
"""
import configparser
import os
from pathlib import Path

from exception import DatabaseConnectionException

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_FILE = PROJECT_ROOT / "config.ini"


class PropertyUtil:

    @staticmethod
    def get_config_file() -> Path:
        return Path(os.environ.get("ESG_CONFIG_FILE", DEFAULT_CONFIG_FILE))

    @staticmethod
    def _read_section(section: str, file_name: str | Path | None = None) -> configparser.SectionProxy:
        path = Path(file_name) if file_name else PropertyUtil.get_config_file()
        if not path.is_file():
            raise DatabaseConnectionException(f"Settings file not found: {path}")
        parser = configparser.ConfigParser()
        parser.read(path, encoding="utf-8")
        if not parser.has_section(section):
            raise DatabaseConnectionException(f"Section [{section}] is missing in {path}")
        return parser[section]

    @staticmethod
    def get_property_string(file_name: str | Path | None = None) -> str:
        """Return the pyodbc connection string for SQL Server built from the settings file
        (hostname, port, database name, username, password)."""
        cfg = PropertyUtil._read_section("sqlserver", file_name)
        host = cfg.get("host", "").strip()
        database = cfg.get("database", "").strip()
        if not host or not database:
            raise DatabaseConnectionException("Settings file must define 'host' and 'database' under [sqlserver].")

        port = cfg.get("port", "").strip()
        server = f"{host},{port}" if port else host
        parts = [
            f"DRIVER={{{cfg.get('driver', 'ODBC Driver 18 for SQL Server').strip()}}}",
            f"SERVER={server}",
            f"DATABASE={database}",
        ]
        if cfg.getboolean("trusted_connection", fallback=False):
            parts.append("Trusted_Connection=yes")
        else:
            username = cfg.get("username", "").strip()
            if not username:
                raise DatabaseConnectionException(
                    "Set 'username' and 'password' under [sqlserver], or use trusted_connection = yes.")
            parts.append(f"UID={username}")
            parts.append(f"PWD={cfg.get('password', '')}")
        parts.append(f"Encrypt={'yes' if cfg.getboolean('encrypt', fallback=True) else 'no'}")
        parts.append(f"TrustServerCertificate={'yes' if cfg.getboolean('trust_server_certificate', fallback=True) else 'no'}")
        return ";".join(parts) + ";"

    @staticmethod
    def get_database_name(file_name: str | Path | None = None) -> str:
        return PropertyUtil._read_section("sqlserver", file_name).get("database", "").strip()

    @staticmethod
    def get_mongo_settings(file_name: str | Path | None = None) -> tuple[str, str, str]:
        """Return (uri, database name, collection name) for MongoDB."""
        cfg = PropertyUtil._read_section("mongodb", file_name)
        uri = cfg.get("uri", "").strip()
        database = cfg.get("database", "").strip()
        collection = cfg.get("collection", "activity_log").strip()
        if not uri or not database:
            raise DatabaseConnectionException("Settings file must define 'uri' and 'database' under [mongodb].")
        return uri, database, collection
