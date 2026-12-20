from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from main import app
from green_assessment import models
from green_assessment.database import SessionLocal
from green_assessment.services.uda_preassessment_levels import get_preassessment_level
from green_assessment.services.uda_scoring import evaluate_uda_criterion
from green_assessment.services.uda_evidence_value_extraction import extract_scoring_value
from green_assessment.services import uda_model_inference
from green_assessment.services.uda_evidence_scoring import _conflict_notes


@pytest.mark.parametrize("score,level", [
    (39, "Below Certification Threshold"), (40, "Certified"),
    (49, "Certified"), (50, "Silver"), (59, "Silver"),
    (60, "Gold"), (69, "Gold"), (70, "Platinum"),
])
def test_level_boundaries(score, level):
    assert get_preassessment_level(score)["level"] == level


def test_master_data_and_empty_workflow():
    with TestClient(app) as client:
        criteria = client.get("/api/green-assessment/uda/criteria").json()
        assert len(criteria) == 44
        assert sum(row["maximum_marks"] for row in criteria) == 99
        created = client.post("/api/green-assessment/projects", json={"project_name": "UNIT TEST ONLY"})
        assert created.status_code == 200
        project_id = created.json()["id"]
        response = client.post(f"/api/green-assessment/projects/{project_id}/prepare-uda-analysis")
        assert response.status_code == 400
        assert "Upload at least one" in response.json()["detail"]
        assert client.delete(f"/api/green-assessment/projects/{project_id}").status_code == 200


def test_numeric_extraction_uses_stored_scoring_rules():
    with TestClient(app):
        with SessionLocal() as db:
            text = "The photovoltaic system supplies 45% of building electricity contract demand."
            extracted = extract_scoring_value("EE3", text)
            criterion = db.query(models.UdaCriterion).filter_by(criterion_code="EE3").one()
            result = evaluate_uda_criterion(criterion, SimpleNamespace(
                metric=extracted.metric, value=extracted.value, values={}
            ))
            assert extracted.value == 45
            assert result.matched_rule is not None
            assert result.awarded_marks == min(result.matched_rule.marks, criterion.maximum_marks)


def test_missing_model_is_not_a_fake_prediction(tmp_path, monkeypatch):
    monkeypatch.setenv("GREENSL_MODEL_DIR", str(tmp_path / "missing"))
    uda_model_inference._load_model.cache_clear()
    with pytest.raises(uda_model_inference.UdaModelInferenceError, match="not found"):
        uda_model_inference.predict_uda_criterion("Test evidence")
    uda_model_inference._load_model.cache_clear()


def test_conflicts_compare_only_the_same_metric():
    def extracted(code, text):
        return (SimpleNamespace(id=1), extract_scoring_value(code, text))
    first = extracted("EE3", "PV supplies 45% of electricity contract demand.")
    second = extracted("EE3", "PV supplies 60% of electricity contract demand.")
    bei = extracted("EE4", "The Building Energy Index is 108 kWh/m2/year.")
    assert _conflict_notes([first, second]) is not None
    assert _conflict_notes([first, bei]) is None


def test_disposed_construction_waste_is_not_wastewater():
    result = extract_scoring_value("WE2", "55% of non-hazardous construction waste is recycled or salvaged rather than disposed.")
    assert result.value is None


def test_coordinated_fixture_nouns_keep_efficiency_context():
    result = extract_scoring_value("WE4", "Water efficient fixtures and accessories are specified for 65% of washroom fixtures.")
    assert result.value == 65
    assert result.metric == "water_efficient_accessories_percentage"


def test_subjective_criterion_remains_manual():
    with TestClient(app):
        with SessionLocal() as db:
            criterion = db.query(models.UdaCriterion).filter_by(criterion_code="IN1").one()
            result = evaluate_uda_criterion(criterion, SimpleNamespace(metric=None, value=99, values={}))
            assert result.requires_manual_review
            assert result.scoring_mode == "not_machine_assessable"
            assert result.awarded_marks == 0


def test_manual_assessment_and_project_cleanup(tmp_path, monkeypatch):
    from green_assessment.routers import projects
    monkeypatch.setattr(projects, "UPLOAD_ROOT", tmp_path / "uploads")
    monkeypatch.setattr(projects, "EXTRACTED_TEXT_ROOT", tmp_path / "text")
    with TestClient(app) as client:
        base = "/api/green-assessment"
        created = client.post(base + "/projects", json={"project_name": "CLEANUP TEST ONLY"}).json()
        project_id = created["id"]
        prefix = base + f"/projects/{project_id}"
        uploaded = client.post(prefix + "/documents", data={"document_category": "Other"}, files={"file": ("DEMO_TEST.csv", b"description\nControlled test only\n", "text/csv")})
        assert uploaded.status_code == 200
        folder = tmp_path / "uploads" / f"project_{project_id}"
        assert folder.is_dir()
        manual = client.patch(prefix + "/uda-assessment/IN1", json={"manual_marks": 1})
        assert manual.status_code == 200
        assert manual.json()["scoring_mode"] == "manual"
        assert client.get(prefix + "/uda-score").json()["total_awarded_marks"] == 1
        assert client.delete(prefix).status_code == 200
        assert client.get(prefix).status_code == 404
        assert not folder.exists()
        with SessionLocal() as db:
            assert db.query(models.UploadedDocument).filter_by(project_id=project_id).count() == 0
            assert db.query(models.UdaProjectAssessment).filter_by(project_id=project_id).count() == 0
