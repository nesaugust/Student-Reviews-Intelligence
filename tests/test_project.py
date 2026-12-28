"""Checks that run without a Databricks workspace.

They catch the mistakes that would break the job: invalid notebooks, theme
lists that drift apart between notebooks, and a wrong job definition.
"""

import ast
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = sorted((ROOT / "notebooks").glob("*.py"))
THEMES = {
    "teaching_clarity", "learning_materials", "assessment", "workload_pacing",
    "feedback_support", "accessibility_platform", "other", "general_feedback",
}


def source(name: str) -> str:
    return next(p for p in NOTEBOOKS if p.name.startswith(name)).read_text(encoding="utf-8")


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_notebook_is_valid_python(path):
    ast.parse(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("notebook", ["03", "04", "06"])
def test_theme_lists_agree(notebook):
    text = source(notebook)
    missing = [t for t in THEMES if f'"{t}"' not in text and f"'{t}'" not in text]
    assert missing == []


def test_extraction_and_gold_use_the_same_prompt_version():
    versions = {re.search(r'RUN_VERSION = "([^"]+)"', source(n))[1] for n in ("03", "04")}
    assert len(versions) == 1


def test_job_runs_existing_notebooks_in_order():
    bundle = yaml.safe_load((ROOT / "databricks.yml").read_text(encoding="utf-8"))
    tasks = bundle["resources"]["jobs"]["student_feedback_pipeline"]["tasks"]
    keys = [t["task_key"] for t in tasks]
    for i, task in enumerate(tasks):
        assert (ROOT / task["notebook_task"]["notebook_path"]).exists()
        assert [d["task_key"] for d in task.get("depends_on", [])] == keys[max(0, i - 1):i]


def test_readme_images_exist():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    images = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", readme)
    assert images
    assert all((ROOT / image).exists() for image in images)
