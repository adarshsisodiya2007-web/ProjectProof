"""Clearly labeled offline Demo Mode generator.

Produces local, rule-based output grounded in keywords and sections actually found
in the user's README so the app can be explored without an API key.
Demo output is always flagged with mode="demo" and an explicit notice.
"""

from __future__ import annotations

import re

from app.checklist import analyze_readme_checklist
from app.schemas import AnalyzeResponse, FeedbackResponse, InterviewQuestion

DEMO_PROVIDER = "Offline Demo Mode"
DEMO_NOTICE = (
    "Demo Mode: generated locally using rule-based templates without a live AI model. "
    "Configure NEBIUS_API_KEY in .env for live AI analysis via Nebius Token Factory."
)

_FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
_HEADING_LINE_RE = re.compile(r"^\s*#{1,6}\s+")
_BADGE_OR_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")

# Tuple of (display_name, regex_pattern) with word-boundary safety to reduce false positives.
_TECH_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Python", re.compile(r"\bpython\b", re.I)),
    ("FastAPI", re.compile(r"\bfastapi\b", re.I)),
    ("Flask", re.compile(r"\bflask\b", re.I)),
    ("Django", re.compile(r"\bdjango\b", re.I)),
    ("JavaScript", re.compile(r"\bjavascript\b", re.I)),
    ("TypeScript", re.compile(r"\btypescript\b", re.I)),
    ("HTML", re.compile(r"\bhtml5?\b", re.I)),
    ("CSS", re.compile(r"\bcss3?\b", re.I)),
    ("React", re.compile(r"\breact(?:\.js|js)?\b", re.I)),
    ("Next.js", re.compile(r"\bnext\.?js\b", re.I)),
    ("Vue", re.compile(r"\bvue(?:\.js|js)?\b", re.I)),
    ("Angular", re.compile(r"\bangular\b", re.I)),
    ("Svelte", re.compile(r"\bsvelte\b", re.I)),
    ("Node.js", re.compile(r"\bnode\.?js\b", re.I)),
    ("Express", re.compile(r"\bexpress(?:\.js|js)?\b", re.I)),
    ("Tailwind CSS", re.compile(r"\btailwind(?:\s*css)?\b", re.I)),
    ("Bootstrap", re.compile(r"\bbootstrap\b", re.I)),
    ("PostgreSQL", re.compile(r"\bpostgres(?:ql)?\b", re.I)),
    ("MySQL", re.compile(r"\bmysql\b", re.I)),
    ("SQLite", re.compile(r"\bsqlite\b", re.I)),
    ("MongoDB", re.compile(r"\bmongo(?:db)?\b", re.I)),
    ("Redis", re.compile(r"\bredis\b", re.I)),
    ("Firebase", re.compile(r"\bfirebase\b", re.I)),
    ("Supabase", re.compile(r"\bsupabase\b", re.I)),
    ("SQLAlchemy", re.compile(r"\bsqlalchemy\b", re.I)),
    ("Prisma", re.compile(r"\bprisma\b", re.I)),
    ("Docker", re.compile(r"\bdocker(?:\s+compose)?\b", re.I)),
    ("Kubernetes", re.compile(r"\bkubernetes\b|\bk8s\b", re.I)),
    ("GitHub Actions", re.compile(r"\bgithub\s+actions\b", re.I)),
    ("AWS", re.compile(r"\baws\b|\bamazon\s+web\s+services\b", re.I)),
    ("Azure", re.compile(r"\bazure\b", re.I)),
    ("Google Cloud", re.compile(r"\bgoogle\s+cloud\b|\bgcp\b", re.I)),
    ("Vercel", re.compile(r"\bvercel\b", re.I)),
    ("Netlify", re.compile(r"\bnetlify\b", re.I)),
    ("Render", re.compile(r"\brender\.com\b|\bdeployed\s+on\s+render\b", re.I)),
    ("PyTorch", re.compile(r"\bpytorch\b", re.I)),
    ("TensorFlow", re.compile(r"\btensorflow\b", re.I)),
    ("scikit-learn", re.compile(r"\bscikit-learn\b|\bsklearn\b", re.I)),
    ("pandas", re.compile(r"\bpandas\b", re.I)),
    ("NumPy", re.compile(r"\bnumpy\b", re.I)),
    ("Streamlit", re.compile(r"\bstreamlit\b", re.I)),
    ("OpenAI API", re.compile(r"\bopenai\b", re.I)),
    ("LangChain", re.compile(r"\blangchain\b", re.I)),
    ("GraphQL", re.compile(r"\bgraphql\b", re.I)),
    ("REST API", re.compile(r"\brest\s+api\b|\brestful\b", re.I)),
    ("WebSockets", re.compile(r"\bwebsockets?\b", re.I)),
    ("pytest", re.compile(r"\bpytest\b", re.I)),
    ("Jest", re.compile(r"\bjest\b", re.I)),
    ("Playwright", re.compile(r"\bplaywright\b", re.I)),
    ("Java", re.compile(r"\bjava\b", re.I)),
    ("Spring Boot", re.compile(r"\bspring\s+boot\b", re.I)),
    ("C++", re.compile(r"(?<![A-Za-z0-9])C\+\+(?![A-Za-z0-9])")),
    ("C#", re.compile(r"(?<![A-Za-z0-9])C#(?![A-Za-z0-9])")),
    ("Rust", re.compile(r"\brust\b", re.I)),
    ("Golang", re.compile(r"\bgolang\b|\bgo\s+\d+\.\d+", re.I)),
    ("Nginx", re.compile(r"\bnginx\b", re.I)),
    ("Linux", re.compile(r"\blinux\b", re.I)),
    ("Git", re.compile(r"\bgit\b", re.I)),
    ("Uvicorn", re.compile(r"\buvicorn\b", re.I)),
    ("Pydantic", re.compile(r"\bpydantic\b", re.I)),
    ("JWT", re.compile(r"\bjwt\b", re.I)),
    ("OAuth", re.compile(r"\boauth\b", re.I)),
    ("Vite", re.compile(r"\bvite\b", re.I)),
]


def extract_technologies(readme: str) -> list[str]:
    """Identify recognizable technologies explicitly mentioned in the README."""
    found: list[str] = []
    for name, pattern in _TECH_PATTERNS:
        if pattern.search(readme):
            found.append(name)
    return found


def _extract_lead_paragraph(readme: str) -> str:
    """Pull the first plain-text descriptive paragraph from the README."""
    cleaned = _FENCED_CODE_RE.sub("", readme)
    cleaned = _BADGE_OR_IMAGE_RE.sub("", cleaned)

    lines: list[str] = []
    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line:
            if lines:
                break
            continue
        if _HEADING_LINE_RE.match(line) or line.startswith(("-", "*", "|", ">")):
            if lines:
                break
            continue
        if line.startswith("[![") or line.startswith("[!"):
            continue
        lines.append(line)

    paragraph = re.sub(r"\s+", " ", " ".join(lines)).strip()
    paragraph = re.sub(r"`([^`]+)`", r"\1", paragraph)
    paragraph = re.sub(r"\*\*([^*]+)\*\*", r"\1", paragraph)
    paragraph = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", paragraph)
    if len(paragraph) > 260:
        paragraph = paragraph[:257].rsplit(" ", 1)[0] + "..."
    return paragraph


def _build_demo_summary(project_name: str, readme: str, technologies: list[str]) -> str:
    lead = _extract_lead_paragraph(readme)
    if lead:
        summary = f"{project_name}: {lead}"
    else:
        summary = (
            f"{project_name} is documented via the submitted README, though a concise "
            "overview paragraph was not detected near the top."
        )

    if technologies:
        tech_preview = ", ".join(technologies[:6])
        if len(technologies) > 6:
            tech_preview += f", and {len(technologies) - 6} more"
        summary += f" Technologies explicitly mentioned in the README include {tech_preview}."
    else:
        summary += " No well-known frameworks or languages were automatically matched in the text."

    return summary


def _build_demo_questions(
    project_name: str,
    technologies: list[str],
    missing_labels: list[str],
) -> list[InterviewQuestion]:
    primary_tech = technologies[0] if len(technologies) >= 1 else "your main stack"
    secondary_tech = technologies[1] if len(technologies) >= 2 else None

    q1 = (
        f"In 60 seconds, walk me through the problem {project_name} solves, who uses it, "
        "and the single most important feature you personally built."
    )

    if secondary_tech:
        q2 = (
            f"Why did you choose {primary_tech} together with {secondary_tech} for {project_name}, "
            "and what trade-off did that choice introduce?"
        )
    else:
        q2 = (
            f"Why did you choose {primary_tech} for {project_name}, "
            "and what alternative did you consider before committing to it?"
        )

    q3 = (
        f"Walk through what happens end-to-end when a user triggers the core flow in {project_name}. "
        "Where could a failure or invalid input happen, and how do you handle it?"
    )

    q4 = (
        f"How did you test and verify {project_name} before demoing it, and what is one bug "
        "or edge case you ran into and fixed?"
    )

    if missing_labels:
        first_missing = missing_labels[0]
        q5 = (
            f"Your README appears to be missing a clear {first_missing} section. "
            f"If an interviewer asks you about {first_missing.lower()} live for {project_name}, "
            "how would you explain it clearly right now?"
        )
    else:
        q5 = (
            f"If {project_name} suddenly had 10x more users or data tomorrow, what is the first "
            "bottleneck you would investigate and how would you measure it?"
        )

    return [
        InterviewQuestion(id=1, focus="Project Pitch", question=q1),
        InterviewQuestion(id=2, focus="Tech Choices", question=q2),
        InterviewQuestion(id=3, focus="System Flow & Edge Cases", question=q3),
        InterviewQuestion(id=4, focus="Testing & Debugging", question=q4),
        InterviewQuestion(id=5, focus="Demo Readiness", question=q5),
    ]


def analyze_demo(project_name: str, readme: str) -> AnalyzeResponse:
    """Run offline demo analysis (plus the real deterministic README checklist)."""
    checklist = analyze_readme_checklist(readme)
    technologies = extract_technologies(readme)
    missing_labels = [item.label for item in checklist.items if not item.present]
    summary = _build_demo_summary(project_name, readme, technologies)
    questions = _build_demo_questions(project_name, technologies, missing_labels)

    return AnalyzeResponse(
        project_name=project_name,
        mode="demo",
        provider=DEMO_PROVIDER,
        model=None,
        notice=DEMO_NOTICE,
        summary=summary,
        technologies=technologies,
        questions=questions,
        checklist=checklist,
    )


def feedback_demo(
    project_name: str,
    readme: str,
    question: str,
    answer: str,
    technologies: list[str],
) -> FeedbackResponse:
    """Provide clearly labeled, rule-based feedback on a practice answer."""
    words = answer.split()
    word_count = len(words)
    lower_answer = answer.lower()

    available_techs = technologies or extract_technologies(readme)
    mentioned_techs = [t for t in available_techs if t.lower() in lower_answer]

    has_reasoning = any(
        cue in lower_answer
        for cue in ("because", "so that", "trade-off", "tradeoff", "instead of", "reason", "chose")
    )
    has_action = any(
        cue in lower_answer
        for cue in ("built", "implemented", "tested", "handled", "validated", "fixed", "designed", "added", "used")
    )
    has_result = any(
        cue in lower_answer
        for cue in ("result", "reduced", "improved", "prevented", "worked", "verified", "passed", "faster", "%", "users")
    )

    strengths: list[str] = []
    gaps: list[str] = []

    if word_count >= 25:
        strengths.append(f"Good level of detail ({word_count} words), enough to sound conversational rather than rushed.")
    else:
        gaps.append(
            f"Your answer is fairly short ({word_count} words). Aim for 40–90 words (roughly 30–60 seconds spoken)."
        )

    if mentioned_techs:
        strengths.append(
            f"Anchored your answer in project technologies ({', '.join(mentioned_techs[:4])})."
        )
    elif available_techs:
        gaps.append(
            f"Consider naming the specific tools you used from your README (for example: {', '.join(available_techs[:3])})."
        )

    if has_reasoning:
        strengths.append("Explained the reasoning or trade-off behind a decision — interviewers listen closely for this.")
    else:
        gaps.append("Add a brief 'why' — explain why you picked this approach or what trade-off you accepted.")

    if has_action:
        strengths.append("Uses concrete ownership language describing what you built, handled, or tested.")
    else:
        gaps.append("Clarify your personal contribution using action verbs (e.g., 'I designed...', 'I validated...', 'I tested...').")

    if has_result:
        strengths.append("Includes an outcome or verification cue that closes the loop on your answer.")
    else:
        gaps.append("Finish with a concrete outcome, test check, or lesson learned from building it.")

    score = sum(
        [
            word_count >= 25,
            bool(mentioned_techs) or not available_techs,
            has_reasoning,
            has_action,
            has_result,
        ]
    )

    if score >= 4:
        rating = "strong"
    elif score >= 2:
        rating = "good"
    else:
        rating = "needs_work"

    if not strengths:
        strengths.append("You took a clear first pass at answering the question.")

    suggestion = (
        f"Try a 3-part structure for {project_name}: (1) state the direct answer in one sentence, "
        "(2) mention one concrete technical choice or edge case from your own implementation and why you handled it that way, "
        "and (3) close with how you verified it or what you would improve next."
    )

    follow_up = (
        "If an interviewer pushes one level deeper, what specific example or failure case from your project "
        "would you point to next?"
    )

    return FeedbackResponse(
        mode="demo",
        provider=DEMO_PROVIDER,
        model=None,
        notice=DEMO_NOTICE,
        rating=rating,
        strengths=strengths,
        gaps=gaps,
        suggestion=suggestion,
        follow_up_question=follow_up,
    )
