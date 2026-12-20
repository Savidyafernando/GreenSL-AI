import os
import tempfile
import pytest

# Use a new database for tests, never the interactive application's project data.
_database_directory = tempfile.TemporaryDirectory(prefix="greensl-ai-tests-")
os.environ["GREENSL_DATABASE_PATH"] = os.path.join(_database_directory.name, "test.db")


@pytest.fixture(autouse=True)
def isolated_filesystem(tmp_path, monkeypatch):
    from green_assessment.routers import projects
    from green_assessment.services import document_extraction
    monkeypatch.setattr(projects, "UPLOAD_ROOT", tmp_path / "uploads")
    monkeypatch.setattr(projects, "EXTRACTED_TEXT_ROOT", tmp_path / "text")
    monkeypatch.setattr(document_extraction, "EXTRACTED_TEXT_ROOT", tmp_path / "text")


def pytest_sessionfinish(session, exitstatus):
    from green_assessment.database import engine
    engine.dispose()
    _database_directory.cleanup()
