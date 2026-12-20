"""Opt-in live API test using only newly authored controlled sample documents."""
import json
import time
from pathlib import Path
from types import SimpleNamespace

import httpx

from green_assessment import models
from green_assessment.database import SessionLocal
from green_assessment.services.uda_scoring import evaluate_uda_criterion

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8100/api/green-assessment"


def main():
    started = time.perf_counter()
    with httpx.Client(base_url=BASE, timeout=240) as client:
        def request(method, path, **kwargs):
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()

        project = request("POST", "/projects", json={
            "project_name": "GreenSL-AI Standalone DEMO / TEST",
            "description": "Controlled sample documents only; not real client evidence.",
            "location": "Demonstration only", "building_type": "Office",
        })
        project_id = project["id"]
        prefix = f"/projects/{project_id}"
        samples = [
            ("DEMO_Energy.pdf", "Energy Reports", "application/pdf"),
            ("DEMO_Water.docx", "Water Reports", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            ("DEMO_Indoor_Scanned.pdf", "Indoor Environmental Quality Reports", "application/pdf"),
        ]

        def upload(name, category, mime):
            with (ROOT / "samples" / name).open("rb") as stream:
                return request("POST", prefix + "/documents", data={"document_category": category}, files={"file": (name, stream, mime)})

        for sample in samples:
            upload(*sample)
        initial = request("POST", prefix + "/prepare-uda-analysis")
        assert initial["documents_failed"] == 0
        methods = {row["extraction_method"] for row in initial["document_results"]}
        assert any("ocr" in method.lower() for method in methods)
        scoring = initial["evidence_scoring"]
        assert scoring and scoring["scored_count"] > 0
        first_ee3 = next(row for row in scoring["criteria"] if row["criterion_code"] == "EE3")
        assert first_ee3["proposed_input_value"] == 45
        request("PATCH", prefix + "/uda-scoring-from-evidence/EE3", json={"reviewed_status": "confirmed"})
        repeated = request("POST", prefix + "/prepare-uda-analysis")
        assert repeated["chunks_created"] == 0
        assert repeated["total_chunks"] == initial["total_chunks"]
        assert repeated["analysis"]["total_chunks"] == initial["analysis"]["total_chunks"]
        assert repeated["analysis"]["analyzed_chunks"] == initial["analysis"]["analyzed_chunks"]
        assert repeated["evidence_scoring"]["summary_count"] == initial["evidence_scoring"]["summary_count"]
        ee3 = next(row for row in repeated["evidence_scoring"]["criteria"] if row["criterion_code"] == "EE3")
        assert ee3["reviewed_status"] == "confirmed"
        request("PATCH", prefix + "/uda-scoring-from-evidence/EE3", json={"reviewed_status": "corrected", "specialist_value": 42})
        corrected = request("POST", prefix + "/prepare-uda-analysis")
        ee3 = next(row for row in corrected["evidence_scoring"]["criteria"] if row["criterion_code"] == "EE3")
        assert ee3["specialist_value"] == 42 and ee3["reviewed_status"] == "corrected"
        request("PATCH", prefix + "/uda-scoring-from-evidence/EE3", json={"reviewed_status": "confirmed", "specialist_value": 45})
        upload("DEMO_Materials.pdf", "Material Specifications", "application/pdf")
        added_materials = request("POST", prefix + "/prepare-uda-analysis")
        assert added_materials["documents_processed"] == 1
        upload("DEMO_Fixtures.docx", "Water Reports", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        upload("DEMO_Wastewater.docx", "Water Reports", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        final = request("POST", prefix + "/prepare-uda-analysis")
        summaries = final["evidence_scoring"]["criteria"]
        expected_inputs = {"EE3": 45, "EE4": 108, "EE6": 0.99, "EQ1": 900, "MR2": 5, "MR4": 30, "MR7": 55, "SM10": 6, "WE1": 12, "WE2": 50, "WE4": 65}
        by_code = {row["criterion_code"]: row for row in summaries}
        for code, expected in expected_inputs.items():
            assert code in by_code, f"Missing expected sample input {code}"
            assert by_code[code]["proposed_input_value"] == expected, (code, by_code[code])
        validated_scores = []
        with SessionLocal() as db:
            for row in summaries:
                if row["scoring_status"] != "scored":
                    continue
                criterion = db.query(models.UdaCriterion).filter_by(criterion_code=row["criterion_code"]).one()
                value = row["specialist_value"] if row["specialist_value"] is not None else row["proposed_input_value"]
                result = evaluate_uda_criterion(criterion, SimpleNamespace(metric=row["proposed_input_metric"], value=value, values={}))
                assert result.awarded_marks == row["proposed_score"]
                validated_scores.append({k: row[k] for k in ["criterion_code", "proposed_input_value", "proposed_score", "maximum_marks", "reviewed_status", "source_document_name", "source_page"]})
        score = request("GET", prefix + "/uda-score")
        recommendations = {}
        for mode in ("low_cost", "maximum_score", "target_score"):
            params = {"mode": mode}
            if mode == "target_score":
                params["target"] = min(score["total_awarded_marks"] + 5, 99)
            response = request("GET", prefix + "/uda-recommendations", params=params)
            assert response["current_score"] == score["total_awarded_marks"]
            assert response["current_preassessment_level"] == score["current_preassessment_level"]
            recommendations[mode] = {key: response[key] for key in ["current_score", "potential_score", "potential_preassessment_level", "recommendations_count", "total_potential_gain"]}
        score_after = request("GET", prefix + "/uda-score")
        assert score_after == score
        assessment = request("GET", prefix + "/uda-assessment")
        ee3_assessment = next(row for row in assessment if row["criterion_code"] == "EE3")
        assert ee3_assessment["score_source"] == "evidence_confirmed"
        report = {
            "test_type": "Controlled functionality test, not model accuracy evaluation",
            "project_id": project_id, "duration_seconds": round(time.perf_counter() - started, 2),
            "extraction": final["document_results"], "total_chunks": final["total_chunks"],
            "analysis": final["analysis"], "validated_scores": validated_scores,
            "score": score, "recommendations": recommendations,
            "repeat_no_new_chunks": repeated["chunks_created"] == 0,
            "confirmation_survived": True, "correction_survived": True,
            "only_new_document_processed": added_materials["documents_processed"] == 1,
            "assessment_endpoint_responded": bool(assessment),
            "recommendations_are_read_only": True,
        }
        (ROOT / "docs" / "LOCAL_TEST_RESULTS.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({"project_id": project_id, "score": score["total_awarded_marks"], "level": score["current_preassessment_level"], "scored_criteria": len(validated_scores)}, indent=2))


if __name__ == "__main__":
    main()
