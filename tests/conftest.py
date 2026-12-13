"""Test fixtures.

The tests use tests/test_config.ini -> SQL Server database CarbonESGDB_Test and MongoDB database
carbon_esg_log_test. Before EVERY test the SQL schema and sample data are rebuilt from the same
scripts in sql/ and the MongoDB log collection is emptied, so tests can run in any order.
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["ESG_CONFIG_FILE"] = str(ROOT / "tests" / "test_config.ini")

import pyodbc  # noqa: E402
import pytest  # noqa: E402

from dao import ESGTrackerServiceImpl  # noqa: E402
from util import DBConnUtil, MongoConnUtil, PropertyUtil  # noqa: E402

SQL_DIR = ROOT / "sql"


def _script_batches(path: Path) -> list[str]:
    """Split a T-SQL script on GO lines and drop USE statements (the test DB is chosen by the connection)."""
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"(?im)^\s*USE\s+\w+\s*;\s*$", "", text)
    return [batch for batch in re.split(r"(?im)^\s*GO\s*$", text) if batch.strip()]


@pytest.fixture(scope="session")
def admin_connection():
    connection_string = PropertyUtil.get_property_string()
    database = PropertyUtil.get_database_name()
    master = connection_string.replace(f"DATABASE={database};", "DATABASE=master;")
    setup = pyodbc.connect(master, autocommit=True)
    setup.execute(f"IF DB_ID(N'{database}') IS NULL CREATE DATABASE [{database}]")
    setup.close()
    connection = pyodbc.connect(connection_string, autocommit=True)
    yield connection
    connection.close()


@pytest.fixture
def service(admin_connection):
    DBConnUtil.close_connection()
    for script in ("01_create_tables.sql", "02_sample_data.sql"):
        for batch in _script_batches(SQL_DIR / script):
            admin_connection.execute(batch)
    MongoConnUtil.get_database()[MongoConnUtil.get_collection_name()].delete_many({})
    svc = ESGTrackerServiceImpl()
    yield svc
    DBConnUtil.close_connection()
