"""MongoDB activity log: one document per successful business operation.

Document shape:
{
    "operation":    "VERIFY_ACTIVITY",          # what happened
    "entity":       "activity_record",          # which kind of record
    "record_id":    33,                         # the related record ID
    "performed_by": "verifier.meera",           # who performed it
    "performed_at": datetime,                   # date and time
    "details":      { ... }                     # details sub-document
}
"""
from datetime import date, datetime, time
from decimal import Decimal

from bson.decimal128 import Decimal128
from pymongo import ASCENDING, DESCENDING
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from exception import DatabaseConnectionException
from util.mongo_conn_util import MongoConnUtil


class ActivityLogDao:

    def __init__(self, collection: Collection | None = None):
        self._collection = collection
        self._indexes_ready = False

    def _get_collection(self) -> Collection:
        if self._collection is None:
            self._collection = MongoConnUtil.get_database()[MongoConnUtil.get_collection_name()]
        if not self._indexes_ready:
            try:
                self._collection.create_index([("record_id", ASCENDING), ("entity", ASCENDING)])
                self._collection.create_index([("performed_at", DESCENDING)])
            except PyMongoError as ex:
                raise DatabaseConnectionException(f"MongoDB error: {ex}") from ex
            self._indexes_ready = True
        return self._collection

    @staticmethod
    def _to_bson(value: object) -> object:
        """BSON has no Decimal or date type: store Decimal as Decimal128 and date as datetime."""
        if isinstance(value, Decimal):
            return Decimal128(value)
        if isinstance(value, datetime):
            return value
        if isinstance(value, date):
            return datetime.combine(value, time.min)
        if isinstance(value, dict):
            return {str(k): ActivityLogDao._to_bson(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [ActivityLogDao._to_bson(v) for v in value]
        return value

    def insert_log(self, operation: str, entity: str, record_id: int | str, performed_by: str,
                   details: dict | None = None) -> str:
        document = {
            "operation": operation,
            "entity": entity,
            "record_id": record_id,
            "performed_by": performed_by,
            "performed_at": datetime.now().replace(microsecond=0),
            "details": self._to_bson(details or {}),
        }
        try:
            result = self._get_collection().insert_one(document)
        except PyMongoError as ex:
            raise DatabaseConnectionException(f"Could not write the activity log to MongoDB: {ex}") from ex
        return str(result.inserted_id)

    def find_by_record_id(self, record_id: int | str, entity: str | None = None) -> list[dict]:
        query: dict = {"record_id": record_id}
        if entity:
            query["entity"] = entity
        return self._find(query)

    def find_by_date_range(self, start: datetime, end: datetime) -> list[dict]:
        return self._find({"performed_at": {"$gte": start, "$lte": end}})

    def find_recent(self, limit: int = 20) -> list[dict]:
        return self._find({}, limit)

    def count_by_operation(self) -> list[dict]:
        pipeline = [
            {"$group": {"_id": "$operation", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
            {"$project": {"_id": 0, "operation": "$_id", "count": 1}},
        ]
        try:
            return list(self._get_collection().aggregate(pipeline))
        except PyMongoError as ex:
            raise DatabaseConnectionException(f"Could not read the activity log from MongoDB: {ex}") from ex

    def _find(self, query: dict, limit: int = 0) -> list[dict]:
        try:
            cursor = self._get_collection().find(query, {"_id": 0}).sort("performed_at", DESCENDING)
            if limit:
                cursor = cursor.limit(limit)
            return list(cursor)
        except PyMongoError as ex:
            raise DatabaseConnectionException(f"Could not read the activity log from MongoDB: {ex}") from ex
