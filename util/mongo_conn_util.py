"""MongoDB helper: returns the database object from the URI and database name in the settings file."""
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from exception import DatabaseConnectionException
from util.property_util import PropertyUtil


class MongoConnUtil:
    _client: MongoClient | None = None
    _database_name: str | None = None

    @staticmethod
    def get_database() -> Database:
        if MongoConnUtil._client is None:
            uri, database_name, _ = PropertyUtil.get_mongo_settings()
            try:
                client = MongoClient(uri, serverSelectionTimeoutMS=3000)
                client.admin.command("ping")
            except PyMongoError as ex:
                raise DatabaseConnectionException(f"Could not connect to MongoDB: {ex}") from ex
            MongoConnUtil._client = client
            MongoConnUtil._database_name = database_name
        return MongoConnUtil._client[MongoConnUtil._database_name]

    @staticmethod
    def get_collection_name() -> str:
        return PropertyUtil.get_mongo_settings()[2]

    @staticmethod
    def close_connection() -> None:
        if MongoConnUtil._client is not None:
            MongoConnUtil._client.close()
            MongoConnUtil._client = None
            MongoConnUtil._database_name = None
