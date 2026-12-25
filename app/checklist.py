"""Deterministic README checklist analyzer.

Checks for four essential portfolio README sections:
1. Setup instructions
2. Architecture
3. Usage
4. Demo link

Suggestions are intentionally generic and never invent project-specific details.
"""

from __future__ import annotations

import re

from app.schemas import ChecklistItem, ChecklistResult

_FENCED_CODE_BLOCK_RE = re.compile(r"(^|\n)(`{3,}|~{3,})[^\n]*\n.*?\n\2[ \t]*(?=\n|$)", re.DOTALL)
_HEADING_RE = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
_MARKDOWN_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")
_MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\((https?://[^)\s]+)\)", re.IGNORECASE)
_BARE_URL_RE = re.compile(r"https?://[^\s<>)\]]+", re.IGNORECASE)

_SETUP_HEADINGS = re.compile(
    r"\b("
    r"setup|set up|install|installation|getting started|quick\s*start|"
    r"local\s+development|local\s+setup|prerequisites|run\s+locally|"
    r"running\s+locally|build\s+and\s+run|environment\s+setup|configuration"
    r")\b",
    re.IGNORECASE,
)

_SETUP_COMMANDS = re.compile(
    r"\b("
    r"pip\s+install|poetry\s+install|uv\s+(?:sync|pip\s+install)|"
    r"npm\s+install|npm\s+ci|yarn\s+install|pnpm\s+install|"
    r"cargo\s+build|go\s+mod\s+download|mvn\s+install|gradle\s+build|"
    r"docker\s+compose\s+up|docker-compose\s+up|git\s+clone|python\s+-m\s+venv|"
    r"virtualenv|conda\s+env\s+create|cp\s+\.env\.example|copy\s+\.env\.example"
    r")\b",
    re.IGNORECASE,
)

_ARCHITECTURE_HEADINGS = re.compile(
    r"\b("
    r"architecture|system\s+design|design\s+overview|how\s+it\s+works|"
    r"project\s+structure|folder\s+structure|directory\s+structure|"
    r"data\s+flow|system\s+overview|components|high[\s-]level\s+design"
    r")\b",
    re.IGNORECASE,
)

_ARCHITECTURE_BODY_CUES = re.compile(
    r"```mermaid\b|\b(?:architecture|data\s+flow|request\s+flow|system\s+design|"
    r"component\s+diagram|high[\s-]level\s+design)\b",
    re.IGNORECASE,
)

_USAGE_HEADINGS = re.compile(
    r"\b("
    r"usage|how\s+to\s+use|examples?|running\s+the\s+app|"
    r"api\s+endpoints?|api\s+reference|cli\s+usage|commands|walkthrough"
    r")\b",
    re.IGNORECASE,
)

_USAGE_BODY_CUES = re.compile(
    r"\b("
    r"uvicorn\s+|npm\s+run\s+(?:dev|start)|pnpm\s+(?:dev|start)|yarn\s+(?:dev|start)|"
    r"flask\s+run|streamlit\s+run|python\s+[\w/\\.-]+\.py|curl\s+-|http://localhost:\d+|"
    r"GET\s+/|POST\s+/"
    r")",
    re.IGNORECASE,
)

_DEMO_HEADINGS = re.compile(
    r"\b(demo|live\s+demo|video\s+demo|live\s+site|live\s+app|deployed|deployment|preview|try\s+it)\b",
    re.IGNORECASE,
)

_DEMO_LINK_LABEL = re.compile(
    r"\b(demo|live|try\s+it|preview|video|walkthrough|loom|youtube|deployed|app\s+link)\b",
    re.IGNORECASE,
)

_DEMO_HOST_PATTERNS = re.compile(
    r"https?://(?:www\.)?(?:"
    r"[^/\s]+\.vercel\.app|"
    r"[^/\s]+\.netlify\.app|"
    r"[^/\s]+\.onrender\.com|"
    r"[^/\s]+\.railway\.app|"
    r"[^/\s]+\.fly\.dev|"
    r"[^/\s]+\.streamlit\.app|"
    r"[^/\s]+\.herokuapp\.com|"
    r"[^/\s]+\.pages\.dev|"
    r"[^/\s]+\.github\.io|"
    r"huggingface\.co/spaces/|"
    r"youtu\.be/|"
    r"youtube\.com/(?:watch|shorts|embed)|"
    r"loom\.com/share/|"
    r"vimeo\.com/\d+"
    r")",
    re.IGNORECASE,
)

_EXCLUDED_URL_PATTERNS = re.compile(
    r"localhost|127\.0\.0\.1|0\.0\.0\.0|example\.com|your-?domain|placeholder|"
    r"img\.shields\.io|badgen\.net|badge\.fury\.io|codecov\.io|"
    r"\.git(?:$|[?#])|opensource\.org|choosealicense\.com|shields\.io",
    re.IGNORECASE,
)


def _strip_fenced_code_blocks(text: str) -> str:
    return _FENCED_CODE_BLOCK_RE.sub("\n", text)


def _extract_headings_with_sections(markdown_without_code: str) -> list[tuple[str, str]]:
    """Return (heading_text, section_body) tuples from Markdown text."""
    matches = list(_HEADING_RE.finditer(markdown_without_code))
    sections: list[tuple[str, str]] = []
    for idx, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown_without_code)
        body = markdown_without_code[start:end].strip()
        sections.append((heading, body))
    return sections


def _find_heading(sections: list[tuple[str, str]], pattern: re.Pattern[str]) -> tuple[str, str] | None:
    for heading, body in sections:
        if pattern.search(heading):
            return heading, body
    return None


def _is_valid_demo_url(url: str) -> bool:
    cleaned = url.rstrip(".,;:!?")
    return bool(cleaned and not _EXCLUDED_URL_PATTERNS.search(cleaned))


def _check_setup(readme: str, sections: list[tuple[str, str]]) -> ChecklistItem:
    matched = _find_heading(sections, _SETUP_HEADINGS)
    if matched:
        heading, _ = matched
        return ChecklistItem(
            key="setup_instructions",
            label="Setup Instructions",
            present=True,
            evidence=f'Found heading "{heading}".',
            suggestion="Looks covered. Double-check that prerequisites and required environment variables match a clean install.",
        )

    cmd_match = _SETUP_COMMANDS.search(readme)
    if cmd_match:
        return ChecklistItem(
            key="setup_instructions",
            label="Setup Instructions",
            present=True,
            evidence=f'No dedicated setup heading, but found install command "{cmd_match.group(0)}".',
            suggestion="Consider grouping install and environment steps under a dedicated `## Setup Instructions` heading for quick scanning.",
        )

    return ChecklistItem(
        key="setup_instructions",
        label="Setup Instructions",
        present=False,
        evidence="No setup heading or install/environment commands were detected.",
        suggestion=(
            "Add a `## Setup Instructions` section listing prerequisites, how to clone and install "
            "dependencies, required environment variables (without real secrets), and the steps to run locally."
        ),
    )


def _check_architecture(readme: str, no_code: str, sections: list[tuple[str, str]]) -> ChecklistItem:
    matched = _find_heading(sections, _ARCHITECTURE_HEADINGS)
    if matched:
        heading, _ = matched
        return ChecklistItem(
            key="architecture",
            label="Architecture",
            present=True,
            evidence=f'Found heading "{heading}".',
            suggestion="Looks covered. Keep the component overview aligned with the actual repository structure.",
        )

    if _ARCHITECTURE_BODY_CUES.search(readme) and (
        "```mermaid" in readme.lower()
        or re.search(r"\b(data\s+flow|request\s+flow|component\s+diagram|system\s+design)\b", no_code, re.IGNORECASE)
    ):
        return ChecklistItem(
            key="architecture",
            label="Architecture",
            present=True,
            evidence="No architecture heading, but found diagram or data/request flow description.",
            suggestion="Consider placing this overview under a `## Architecture` heading so reviewers can spot it immediately.",
        )

    return ChecklistItem(
        key="architecture",
        label="Architecture",
        present=False,
        evidence="No architecture, system design, data flow, or project structure section was detected.",
        suggestion=(
            "Add an `## Architecture` section with a brief overview of your main components, how data "
            "moves between them, and a short folder tree or simple diagram showing the key modules."
        ),
    )


def _check_usage(readme: str, sections: list[tuple[str, str]]) -> ChecklistItem:
    matched = _find_heading(sections, _USAGE_HEADINGS)
    if matched:
        heading, _ = matched
        return ChecklistItem(
            key="usage",
            label="Usage",
            present=True,
            evidence=f'Found heading "{heading}".',
            suggestion="Looks covered. Make sure the example shows a typical input and what output a user should expect.",
        )

    cmd_match = _USAGE_BODY_CUES.search(readme)
    if cmd_match:
        return ChecklistItem(
            key="usage",
            label="Usage",
            present=True,
            evidence=f'No dedicated usage heading, but found run/usage cue "{cmd_match.group(0).strip()}".',
            suggestion="Consider adding a `## Usage` heading with one clear end-to-end example so readers can try the project quickly.",
        )

    return ChecklistItem(
        key="usage",
        label="Usage",
        present=False,
        evidence="No usage heading, example workflow, or run command was detected.",
        suggestion=(
            "Add a `## Usage` section explaining how to start and interact with the project, plus at least "
            "one realistic example showing expected input and output."
        ),
    )


def _check_demo_link(no_code: str, sections: list[tuple[str, str]]) -> ChecklistItem:
    # Remove markdown image syntax so screenshots/badges are not counted as live demo links.
    cleaned_no_code = _MARKDOWN_IMAGE_RE.sub("", no_code)

    # 1. Check links inside a Demo / Live Demo / Deployment section.
    demo_section = _find_heading(sections, _DEMO_HEADINGS)
    if demo_section:
        heading, body = demo_section
        cleaned_body = _MARKDOWN_IMAGE_RE.sub("", body)
        urls = [m.group(2) for m in _MARKDOWN_LINK_RE.finditer(cleaned_body)]
        urls.extend(_BARE_URL_RE.findall(cleaned_body))
        valid_urls = [u.rstrip(".,;:!?") for u in urls if _is_valid_demo_url(u)]
        if valid_urls:
            return ChecklistItem(
                key="demo_link",
                label="Demo Link",
                present=True,
                evidence=f'Found link under heading "{heading}": {valid_urls[0]}',
                suggestion="Verify that the link is publicly reachable and matches the current version of your project.",
            )

    # 2. Check explicitly labeled markdown links anywhere in the README.
    for match in _MARKDOWN_LINK_RE.finditer(cleaned_no_code):
        label, url = match.group(1), match.group(2)
        if _DEMO_LINK_LABEL.search(label) and _is_valid_demo_url(url):
            return ChecklistItem(
                key="demo_link",
                label="Demo Link",
                present=True,
                evidence=f'Found labeled demo link "{label.strip()}".',
                suggestion="Verify that the link loads without requiring special credentials.",
            )

    # 3. Check known live-hosting or video-walkthrough URLs anywhere in the README.
    for match in _DEMO_HOST_PATTERNS.finditer(cleaned_no_code):
        candidate = _BARE_URL_RE.match(cleaned_no_code[match.start() :])
        url = candidate.group(0).rstrip(".,;:!?") if candidate else match.group(0)
        if _is_valid_demo_url(url):
            return ChecklistItem(
                key="demo_link",
                label="Demo Link",
                present=True,
                evidence=f"Found hosted demo or walkthrough URL: {url}",
                suggestion="Consider labeling it clearly under a `## Demo` heading near the top of your README.",
            )

    # Heading exists, but no real URL inside it.
    if demo_section:
        heading, _ = demo_section
        return ChecklistItem(
            key="demo_link",
            label="Demo Link",
            present=False,
            evidence=f'Found heading "{heading}", but no live URL or video link was detected under it.',
            suggestion=(
                "Replace any placeholder text under your demo section with a working public link "
                "(such as a deployed URL or a short screen-recorded walkthrough)."
            ),
        )

    return ChecklistItem(
        key="demo_link",
        label="Demo Link",
        present=False,
        evidence="No live demo URL, deployment link, or walkthrough video link was detected.",
        suggestion=(
            "Add a `## Demo` section with a working live link or a short recorded walkthrough video "
            "(for example, showing the main user flow from start to finish). If the project is local-only, "
            "a brief screen recording works well."
        ),
    )


def analyze_readme_checklist(readme: str) -> ChecklistResult:
    """Evaluate a README for Setup Instructions, Architecture, Usage, and Demo Link."""
    no_code = _strip_fenced_code_blocks(readme)
    sections = _extract_headings_with_sections(no_code)

    items = [
        _check_setup(readme, sections),
        _check_architecture(readme, no_code, sections),
        _check_usage(readme, sections),
        _check_demo_link(no_code, sections),
    ]
    present_count = sum(1 for item in items if item.present)
    total_count = len(items)
    return ChecklistResult(
        items=items,
        present_count=present_count,
        missing_count=total_count - present_count,
        total_count=total_count,
    )
