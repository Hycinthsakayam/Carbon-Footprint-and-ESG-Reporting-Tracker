"""TC06: each report R1-R3 returns the expected result for the sample data."""
from decimal import Decimal


def test_tc06_r1_emissions_per_facility_per_quarter(service):
    rows = service.report_emissions_by_facility_quarter()
    assert len(rows) == 26
    by_key = {(r["facility_code"], r["activity_year"], r["activity_quarter"]): r for r in rows}
    assert by_key[("CHN-PLT", 2023, 1)]["total_co2e_kg"] == Decimal("300720.000")
    assert by_key[("MUM-DC", 2024, 3)]["total_co2e_kg"] == Decimal("693840.000")
    assert by_key[("HYD-LAB", 2024, 2)]["total_co2e_tonnes"] == Decimal("8.226")
    assert ("MUM-DC", 2025, 3) not in by_key              # submitted, not verified
    assert sum(r["total_co2e_kg"] for r in rows) == Decimal("4010728.500")


def test_tc06_r1_filtered_by_year(service):
    rows = service.report_emissions_by_facility_quarter(2023)
    assert len(rows) == 8          # CHN Q1-Q4, PUN Q1+Q3, BLR Q2, HYD Q4
    assert {r["activity_year"] for r in rows} == {2023}


def test_tc06_r2_progress_against_each_target(service):
    rows = {r["target_id"]: r for r in service.report_target_progress()}
    assert len(rows) == 5
    chennai = rows[1]
    assert chennai["baseline_kg"] == Decimal("693171.000")
    assert chennai["comparable_baseline_kg"] == Decimal("349086.000")
    assert chennai["current_kg"] == Decimal("290475.000")
    assert chennai["achieved_pct"] == Decimal("16.79")
    assert chennai["progress_pct"] == Decimal("83.95")
    assert chennai["progress_status"] == "In progress"
    assert rows[2]["target_scope"] == "All facilities"
    assert rows[2]["achieved_pct"] == Decimal("8.76")
    assert rows[5]["quarters_compared"] == 1


def test_tc06_r3_five_biggest_emission_sources(service):
    rows = service.report_top_emission_sources(5)
    assert [(r["facility_code"], r["type_code"]) for r in rows] == [
        ("MUM-DC", "ELEC"), ("CHN-PLT", "ELEC"), ("CHN-PLT", "DIESEL"), ("PUN-WH", "ELEC"), ("BLR-OFF", "ELEC")]
    assert rows[0]["total_co2e_kg"] == Decimal("1991940.000")
    assert rows[0]["share_pct"] == Decimal("49.67")


def test_optional_estimate_initiative_saving(service):
    result = service.estimate_initiative_saving(1)        # Rooftop Solar, target baseline 2023
    savings = {r["facility_code"]: r["saving_kg"] for r in result["facilities"]}
    assert savings == {"CHN-PLT": Decimal("83180.520"), "PUN-WH": Decimal("5872.160")}
    assert result["total_saving_kg"] == Decimal("89052.680")
