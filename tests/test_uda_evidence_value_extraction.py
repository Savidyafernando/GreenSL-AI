from green_assessment.services.uda_evidence_value_extraction import extract_scoring_value


def test_ee3_extracts_professional_pv_percentage():
    result = extract_scoring_value(
        "EE3",
        "The photovoltaic system supplies 45% of building electricity contract demand.",
    )

    assert result.metric == "electricity_contract_demand_met_by_solar_percentage"
    assert result.value == 45
    assert not result.negative_evidence


def test_general_without_language_does_not_create_false_zero():
    text = "The energy strategy reduces consumption without compromising occupant comfort."

    ee3 = extract_scoring_value("EE3", text)
    ee4 = extract_scoring_value("EE4", text)

    assert ee3.value is None
    assert not ee3.negative_evidence
    assert ee4.value is None
    assert not ee4.negative_evidence


def test_mr7_rather_than_disposed_extracts_positive_waste_value():
    result = extract_scoring_value(
        "MR7",
        "The construction waste plan requires 55% to be recycled or salvaged rather than disposed.",
    )

    assert result.metric == "nonhazardous_construction_waste_recycled_percentage"
    assert result.value == 55
    assert not result.negative_evidence


def test_we1_explicit_absence_still_returns_zero():
    result = extract_scoring_value("WE1", "No rainwater harvesting system is proposed.")

    assert result.metric == "rainwater_use_percentage"
    assert result.value == 0
    assert result.negative_evidence


def test_we1_extracts_professional_rainwater_percentage():
    result = extract_scoring_value(
        "WE1",
        "Rainwater provides 12% of total building water requirement.",
    )

    assert result.metric == "rainwater_use_percentage"
    assert result.value == 12
    assert not result.negative_evidence


def test_ee6_extracts_power_factor_decimal():
    result = extract_scoring_value(
        "EE6",
        "The power factor correction target is 0.99 at the main low-voltage switchboard.",
    )

    assert result.metric == "power_factor_correction_accuracy"
    assert result.value == 0.99
    assert result.unit == "power factor"


def test_eq1_extracts_ppm_only_with_co2_monitoring_context():
    result = extract_scoring_value(
        "EQ1",
        "CO2 sensors are provided in occupied spaces and controls maintain indoor CO2 below 900 ppm.",
    )

    assert result.metric == "co2_concentration_ppm"
    assert result.value == 900
    assert result.unit == "ppm"


def test_eq1_does_not_extract_ppm_without_co2_sensor_context():
    result = extract_scoring_value(
        "EQ1",
        "The general indoor air quality note references an outdoor baseline of 900 ppm.",
    )

    assert result.value is None


def test_we1_does_not_take_fixture_percentage_from_multitopic_water_text():
    result = extract_scoring_value(
        "WE1",
        (
            "Water efficient fixtures and accessories are proposed for 75% of "
            "washroom fixtures. Rainwater harvesting strategy will be confirmed "
            "in a separate calculation."
        ),
    )

    assert result.value is None


def test_we4_does_not_take_wastewater_percentage_from_multitopic_water_text():
    result = extract_scoring_value(
        "WE4",
        (
            "Recycled wastewater can provide 80% of the applicable non-potable reuse "
            "demand. Water efficient fixture schedules are included in the appendix."
        ),
    )

    assert result.value is None


def test_mr2_does_not_take_existing_building_reuse_percentage():
    result = extract_scoring_value(
        "MR2",
        (
            "Materials containing recycled content account for 5% of material cost. "
            "Separately, 55% of the retained building value is derived from existing "
            "building reuse."
        ),
    )

    assert result.value == 5


def test_mr2_uses_recycled_clause_when_reuse_percentage_is_same_sentence():
    result = extract_scoring_value(
        "MR2",
        (
            "Approximately 8% of the material value is attributed to materials "
            "containing recycled content, and 55% of the retained building value "
            "is derived from the reuse of existing structure."
        ),
    )

    assert result.metric == "recycled_material_value_percentage"
    assert result.value == 8
