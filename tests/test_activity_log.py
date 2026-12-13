"""MongoDB activity log: insert on every successful operation, find by record ID and date range,
count per operation type with an aggregation."""
from datetime import date, timedelta
from decimal import Decimal

from entity import ActivityRecord, Facility


def test_successful_operations_write_log_documents(service):
    service.login("clerk.anita")
    facility_id = service.add_facility(Facility(None, "DEL-OFF", "Delhi Office", "Office", "Delhi", "India"))
    docs = service.find_activity_log_by_record(facility_id, "facility")
    assert len(docs) == 1
    doc = docs[0]
    assert doc["operation"] == "ADD_FACILITY"
    assert doc["performed_by"] == "clerk.anita"
    assert doc["performed_at"] is not None
    assert doc["details"]["facility_code"] == "DEL-OFF"


def test_failed_operation_writes_no_log(service):
    service.login("clerk.anita")
    try:
        service.add_facility(Facility(None, "CHN-PLT", "Copy", "Office", "Chennai", "India"))
    except Exception:
        pass
    assert all(d["operation"] != "ADD_FACILITY" for d in service.get_recent_activity_log(50))


def test_find_by_date_range_and_count_by_operation(service):
    service.login("clerk.rahul")
    record = service.log_activity(ActivityRecord(None, 3, 1, date(2024, 1, 5), Decimal("100")))
    service.submit_activity_record(record.record_id)

    today = date.today()
    assert len(service.find_activity_log_by_date_range(today, today)) == 3          # login, log, submit
    assert service.find_activity_log_by_date_range(today - timedelta(days=10), today - timedelta(days=5)) == []

    counts = {c["operation"]: c["count"] for c in service.count_activity_log_by_operation()}
    assert counts == {"LOGIN": 1, "LOG_ACTIVITY": 1, "SUBMIT_ACTIVITY": 1}
