"""Unit tests for the deterministic README checklist analyzer."""

from pathlib import Path

from app.checklist import analyze_readme_checklist


def _item_map(result):
    return {item.key: item for item in result.items}


def test_complete_readme_passes_all_checks():
    readme = """
# TaskFlow

TaskFlow helps student teams track sprint assignments.

## Setup Instructions

```bash
python -m venv .venv
pip install -r requirements.txt
```

## Architecture

The app has a FastAPI backend, a PostgreSQL database, and a static frontend.

## Usage

Run `uvicorn app.main:app --reload` and open the dashboard.

## Live Demo

Try it live at https://taskflow-demo.vercel.app
"""
    result = analyze_readme_checklist(readme)
    items = _item_map(result)

    assert result.present_count == 4
    assert result.missing_count == 0
    assert result.total_count == 4
    assert all(item.present for item in items.values())


def test_minimal_readme_flags_all_missing_without_inventing_details():
    readme = """
# NotesApp

A small note-taking project built over a weekend.
"""
    result = analyze_readme_checklist(readme)
    items = _item_map(result)

    assert result.present_count == 0
    assert result.missing_count == 4
    for key in ("setup_instructions", "architecture", "usage", "demo_link"):
        assert items[key].present is False
        assert items[key].suggestion
        # Suggestions should stay generic and not invent specific frameworks or URLs.
        assert "fastapi" not in items[key].suggestion.lower()
        assert "react" not in items[key].suggestion.lower()
        assert "http://" not in items[key].suggestion.lower()
        assert "https://" not in items[key].suggestion.lower()


def test_sample_readme_has_setup_and_usage_but_missing_architecture_and_demo():
    sample_path = Path(__file__).resolve().parent.parent / "sample" / "sample_readme.md"
    readme = sample_path.read_text(encoding="utf-8")

    result = analyze_readme_checklist(readme)
    items = _item_map(result)

    assert items["setup_instructions"].present is True
    assert items["usage"].present is True
    assert items["architecture"].present is False
    assert items["demo_link"].present is False
    assert result.present_count == 2
    assert result.missing_count == 2


def test_badges_localhost_and_repo_urls_do_not_count_as_demo_link():
    readme = """
# LocalTool

![Build](https://img.shields.io/badge/build-passing-brightgreen)

## Demo

Coming soon at https://example.com or run locally at http://localhost:8000.
Repo: https://github.com/student/localtool.git
"""
    result = analyze_readme_checklist(readme)
    items = _item_map(result)

    assert items["demo_link"].present is False
    assert "no live url" in items["demo_link"].evidence.lower()


def test_code_block_comments_are_not_mistaken_for_headings():
    readme = """
# ShellHelper

```bash
# Setup
# Architecture
# Usage
# Demo
echo "hello"
```
"""
    result = analyze_readme_checklist(readme)
    items = _item_map(result)

    assert items["setup_instructions"].present is False
    assert items["architecture"].present is False
    assert items["usage"].present is False
    assert items["demo_link"].present is False


def test_youtube_walkthrough_counts_as_demo_link():
    readme = """
# VisionLab

Watch the walkthrough video: https://youtu.be/dQw4w9WgXcQ
"""
    result = analyze_readme_checklist(readme)
    items = _item_map(result)

    assert items["demo_link"].present is True
