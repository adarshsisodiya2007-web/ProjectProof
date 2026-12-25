(() => {
  "use strict";

  const MAX_FILE_BYTES = 200_000;
  const MIN_README_CHARS = 20;
  const MIN_ANSWER_CHARS = 5;

  const state = {
    status: {
      mode: "demo",
      ai_configured: false,
      force_demo_mode: false,
      provider: "Offline Demo Mode",
      model: null,
    },
    currentProject: null, // { projectName, readme, analysis }
    activeTab: "summary",
    feedbackByQuestion: {}, // { [questionId]: feedbackResponse }
    answerDrafts: {}, // { [questionId]: string }
  };

  // DOM helpers
  const $ = (id) => document.getElementById(id);

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (typeof text === "string") node.textContent = text;
    return node;
  }

  function show(node) {
    node.classList.remove("hidden");
  }

  function hide(node) {
    node.classList.add("hidden");
  }

  // Alerts
  function showGlobalAlert(title, message, options = {}) {
    $("globalAlertTitle").textContent = title;
    $("globalAlertMessage").textContent = message;
    if (options.offerDemoFallback) {
      show($("switchDemoBtn"));
    } else {
      hide($("switchDemoBtn"));
    }
    show($("globalAlert"));
  }

  function clearGlobalAlert() {
    hide($("globalAlert"));
    hide($("switchDemoBtn"));
  }

  function showFormError(message) {
    const box = $("formError");
    box.textContent = message;
    show(box);
  }

  function clearFormError() {
    const box = $("formError");
    box.textContent = "";
    hide(box);
  }

  // Mode UI
  function applyStatusUI() {
    const pill = $("modePill");
    const banner = $("inputModeBanner");
    const toggleRow = $("demoToggleRow");

    pill.classList.remove("mode-pill--live", "mode-pill--demo", "mode-pill--loading");
    banner.classList.remove("mode-banner--live", "mode-banner--demo");

    if (state.status.mode === "live") {
      pill.textContent = "Live AI · Nebius";
      pill.classList.add("mode-pill--live");

      banner.textContent = `Live AI connected via ${state.status.provider}${
        state.status.model ? ` (${state.status.model})` : ""
      }. Your README is analyzed server-side; the API key is never sent to the browser.`;
      banner.classList.add("mode-banner--live");
      show(banner);
      show(toggleRow);
    } else {
      pill.textContent = "Demo Mode (Offline)";
      pill.classList.add("mode-pill--demo");

      const reason = state.status.force_demo_mode
        ? "PROJECTPROOF_DEMO_MODE is enabled."
        : "No NEBIUS_API_KEY is configured in .env.";
      banner.textContent = `Demo Mode active — ${reason} Output uses local rule-based templates and is NOT live AI feedback.`;
      banner.classList.add("mode-banner--demo");
      show(banner);
      hide(toggleRow);
      $("useDemoCheckbox").checked = false;
    }
  }

  async function fetchStatus() {
    try {
      const response = await fetch("/api/status");
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      state.status = await response.json();
      applyStatusUI();
    } catch (_err) {
      $("modePill").textContent = "Status unavailable";
      showGlobalAlert(
        "Could not connect to the backend",
        "Make sure the FastAPI server is running, then refresh this page."
      );
    }
  }

  // Char counter & file handling
  function updateCharCount() {
    const len = $("readmeText").value.length;
    $("charCount").textContent = `${len.toLocaleString()} chars`;
  }

  function clearSelectedFile() {
    $("readmeFile").value = "";
    $("uploadedFileName").textContent = "";
    hide($("uploadedFileBadge"));
  }

  async function handleFileSelect(file) {
    clearFormError();
    if (!file) return;

    const lowerName = file.name.toLowerCase();
    const isAllowedExt =
      lowerName.endsWith(".md") || lowerName.endsWith(".markdown") || lowerName.endsWith(".txt");

    if (!isAllowedExt) {
      showFormError("Please upload a Markdown (.md) file.");
      clearSelectedFile();
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      showFormError("That file is too large. Please upload a README smaller than 200 KB.");
      clearSelectedFile();
      return;
    }

    try {
      const text = await file.text();
      $("readmeText").value = text;
      $("uploadedFileName").textContent = `Loaded: ${file.name} (${file.size.toLocaleString()} bytes)`;
      show($("uploadedFileBadge"));
      updateCharCount();

      if (!$("projectName").value.trim()) {
        const headingMatch = text.match(/^#\s+(.+)$/m);
        if (headingMatch && headingMatch[1]) {
          $("projectName").value = headingMatch[1].trim().slice(0, 120);
        }
      }
    } catch (_err) {
      showFormError("Could not read that file. Try pasting your README text directly.");
      clearSelectedFile();
    }
  }

  async function loadSampleReadme() {
    clearFormError();
    clearGlobalAlert();
    const btn = $("loadSampleBtn");
    btn.disabled = true;
    btn.textContent = "Loading…";

    try {
      const response = await fetch("/api/sample");
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || "Could not load sample README.");
      }
      const data = await response.json();
      $("projectName").value = data.project_name;
      $("readmeText").value = data.readme;
      $("uploadedFileName").textContent = `Sample loaded: ${data.filename}`;
      show($("uploadedFileBadge"));
      updateCharCount();
    } catch (err) {
      showFormError(err.message || "Could not load sample README.");
    } finally {
      btn.disabled = false;
      btn.textContent = "Load sample README";
    }
  }

  function setAnalyzeLoading(isLoading, forceDemo) {
    $("analyzeBtn").disabled = isLoading;
    $("clearFormBtn").disabled = isLoading;
    $("loadSampleBtn").disabled = isLoading;

    if (isLoading) {
      const usingDemo = forceDemo || state.status.mode !== "live";
      $("loadingTitle").textContent = usingDemo
        ? "Running offline Demo Mode analysis…"
        : "Analyzing your README with Nebius Token Factory…";
      $("loadingSubtitle").textContent = usingDemo
        ? "Extracting summary, technologies, questions, and checklist locally."
        : "This usually takes a few seconds. Please keep this tab open.";
      show($("analyzeLoading"));
    } else {
      hide($("analyzeLoading"));
    }
  }

  async function extractErrorMessage(response) {
    try {
      const data = await response.json();
      if (typeof data.detail === "string") return data.detail;
      if (Array.isArray(data.detail) && data.detail.length > 0) {
        return data.detail.map((d) => d.msg || "Invalid input.").join(" ");
      }
    } catch (_err) {
      // ignore JSON parse errors
    }
    return `Request failed with HTTP ${response.status}.`;
  }

  // Analyze submit
  async function runAnalyze(forceDemo = false) {
    clearFormError();
    clearGlobalAlert();

    const projectName = $("projectName").value.trim();
    const readme = $("readmeText").value.trim();
    const useDemo = forceDemo || (state.status.mode === "live" && $("useDemoCheckbox").checked);

    if (!projectName) {
      showFormError("Please enter a project name.");
      $("projectName").focus();
      return;
    }
    if (readme.length < MIN_README_CHARS) {
      showFormError(
        `Please paste a README or upload a .md file (at least ${MIN_README_CHARS} characters).`
      );
      $("readmeText").focus();
      return;
    }

    setAnalyzeLoading(true, useDemo);

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_name: projectName,
          readme,
          use_demo: useDemo,
        }),
      });

      if (!response.ok) {
        const message = await extractErrorMessage(response);
        const offerDemoFallback = !useDemo && state.status.mode === "live";
        showGlobalAlert("Analysis failed", message, { offerDemoFallback });
        return;
      }

      const analysis = await response.json();
      state.currentProject = { projectName, readme, analysis };
      state.feedbackByQuestion = {};
      state.answerDrafts = {};
      state.activeTab = "summary";
      renderResults();
      switchScreen("results");
    } catch (_err) {
      showGlobalAlert(
        "Network error",
        "Could not reach the ProjectProof backend. Make sure the server is running.",
        { offerDemoFallback: false }
      );
    } finally {
      setAnalyzeLoading(false, useDemo);
    }
  }

  // Screen & Tab switching
  function switchScreen(name) {
    if (name === "results") {
      hide($("inputScreen"));
      show($("resultsScreen"));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } else {
      hide($("resultsScreen"));
      show($("inputScreen"));
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  function switchTab(tabName) {
    state.activeTab = tabName;
    const tabs = document.querySelectorAll(".tab-btn");
    tabs.forEach((btn) => {
      const isSelected = btn.dataset.tab === tabName;
      btn.classList.toggle("is-active", isSelected);
      btn.setAttribute("aria-selected", String(isSelected));
    });

    ["summary", "interview", "checklist"].forEach((key) => {
      const panel = $(`panel-${key}`);
      if (key === tabName) {
        show(panel);
      } else {
        hide(panel);
      }
    });
  }

  // Render Results
  function renderResults() {
    const { analysis } = state.currentProject;

    $("resultsProjectName").textContent = analysis.project_name;

    const badge = $("resultsModeBadge");
    badge.classList.remove("mode-pill--live", "mode-pill--demo");
    if (analysis.mode === "live") {
      badge.textContent = "Live AI";
      badge.classList.add("mode-pill--live");
      $("resultsMeta").textContent = `Analyzed by ${analysis.provider}${
        analysis.model ? ` · ${analysis.model}` : ""
      }`;
      hide($("resultsDemoBanner"));
    } else {
      badge.textContent = "Demo Mode";
      badge.classList.add("mode-pill--demo");
      $("resultsMeta").textContent = `${analysis.provider} · Local rule-based output`;
      $("resultsDemoBanner").textContent =
        analysis.notice ||
        "Demo Mode: generated locally without a live AI model. Do not treat this as live AI output.";
      show($("resultsDemoBanner"));
    }

    // Tab badges
    $("questionsCountBadge").textContent = String(analysis.questions.length);
    $("checklistCountBadge").textContent = `${analysis.checklist.present_count}/${analysis.checklist.total_count}`;

    renderSummaryTab(analysis);
    renderInterviewTab(analysis);
    renderChecklistTab(analysis);
    switchTab(state.activeTab);
  }

  function renderSummaryTab(analysis) {
    $("summaryText").textContent = analysis.summary;

    const techList = $("techList");
    techList.textContent = "";
    if (analysis.technologies && analysis.technologies.length > 0) {
      hide($("techEmptyState"));
      analysis.technologies.forEach((tech) => {
        techList.appendChild(el("span", "tech-chip", tech));
      });
    } else {
      show($("techEmptyState"));
    }

    const { present_count, missing_count, total_count } = analysis.checklist;
    if (missing_count === 0) {
      $("snapshotText").textContent =
        `All ${total_count} core README sections were found. Jump straight into practicing your 5 interview answers.`;
    } else {
      const word = missing_count === 1 ? "section is" : "sections are";
      $("snapshotText").textContent =
        `${present_count} of ${total_count} core README sections found (${missing_count} ${word} missing). Practice the 5 questions or tighten your README next.`;
    }
  }

  function renderInterviewTab(analysis) {
    const container = $("questionsList");
    container.textContent = "";

    if (!analysis.questions || analysis.questions.length === 0) {
      show($("questionsEmptyState"));
      return;
    }
    hide($("questionsEmptyState"));

    analysis.questions.forEach((q) => {
      const card = el("article", "question-card");
      card.dataset.questionId = String(q.id);

      const header = el("div", "question-header");
      header.appendChild(el("span", "question-number", `Question ${q.id} of ${analysis.questions.length}`));
      header.appendChild(el("span", "focus-tag", q.focus));

      const questionEl = el("h3", "question-text", q.question);

      const answerLabel = el("label", "sr-only", `Your answer for question ${q.id}`);
      answerLabel.setAttribute("for", `answer-${q.id}`);

      const textarea = el("textarea", "answer-textarea");
      textarea.id = `answer-${q.id}`;
      textarea.rows = 3;
      textarea.maxLength = 5000;
      textarea.placeholder = "Type your spoken-style answer here (aim for 30–60 seconds of detail)…";
      textarea.value = state.answerDrafts[q.id] || "";
      textarea.addEventListener("input", () => {
        state.answerDrafts[q.id] = textarea.value;
      });

      const actions = el("div", "question-actions");
      const hint = el(
        "span",
        "char-count",
        analysis.mode === "demo"
          ? "Feedback uses offline Demo Mode"
          : "Feedback uses Live AI (Nebius)"
      );

      const feedbackBtn = el("button", "btn btn--primary btn--sm", "Get Feedback");
      feedbackBtn.type = "button";

      const errorBox = el("div", "question-error hidden");
      errorBox.setAttribute("role", "alert");

      const feedbackSlot = el("div");

      feedbackBtn.addEventListener("click", () =>
        requestFeedback(q, textarea, feedbackBtn, errorBox, feedbackSlot)
      );

      actions.appendChild(hint);
      actions.appendChild(feedbackBtn);

      card.appendChild(header);
      card.appendChild(questionEl);
      card.appendChild(answerLabel);
      card.appendChild(textarea);
      card.appendChild(actions);
      card.appendChild(errorBox);
      card.appendChild(feedbackSlot);

      if (state.feedbackByQuestion[q.id]) {
        renderFeedbackCard(feedbackSlot, state.feedbackByQuestion[q.id]);
      }

      container.appendChild(card);
    });
  }

  async function requestFeedback(q, textarea, button, errorBox, feedbackSlot) {
    hide(errorBox);
    errorBox.textContent = "";

    const answer = textarea.value.trim();
    if (answer.length < MIN_ANSWER_CHARS) {
      errorBox.textContent = `Please write a brief answer first (at least ${MIN_ANSWER_CHARS} characters).`;
      show(errorBox);
      textarea.focus();
      return;
    }

    const { projectName, readme, analysis } = state.currentProject;
    const useDemo = analysis.mode === "demo";

    button.disabled = true;
    button.textContent = "";
    button.appendChild(el("span", "spinner spinner--sm"));
    button.appendChild(el("span", "", "Reviewing…"));

    try {
      const response = await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_name: projectName,
          readme,
          question: q.question,
          answer,
          technologies: analysis.technologies || [],
          use_demo: useDemo,
        }),
      });

      if (!response.ok) {
        const message = await extractErrorMessage(response);
        errorBox.textContent = message;
        show(errorBox);
        return;
      }

      const feedback = await response.json();
      state.feedbackByQuestion[q.id] = feedback;
      renderFeedbackCard(feedbackSlot, feedback);
    } catch (_err) {
      errorBox.textContent = "Could not reach the backend to review your answer. Please retry.";
      show(errorBox);
    } finally {
      button.disabled = false;
      button.textContent = "Get Feedback";
    }
  }

  function renderFeedbackCard(container, feedback) {
    container.textContent = "";

    const ratingLabels = {
      strong: "Strong Answer",
      good: "Good Foundation",
      needs_work: "Needs More Detail",
    };

    const box = el("div", "feedback-box");

    const top = el("div", "feedback-top");
    const badge = el(
      "span",
      `rating-badge rating-badge--${feedback.rating}`,
      ratingLabels[feedback.rating] || "Feedback"
    );
    const source = el(
      "span",
      feedback.mode === "demo" ? "feedback-source feedback-source--demo" : "feedback-source",
      feedback.mode === "demo" ? "Demo Mode · Rule-based feedback" : `Live AI · ${feedback.provider}`
    );
    top.appendChild(badge);
    top.appendChild(source);
    box.appendChild(top);

    const grid = el("div", "feedback-grid");

    const strengthsCol = el("div", "feedback-section");
    strengthsCol.appendChild(el("h4", "", "What worked"));
    if (feedback.strengths && feedback.strengths.length > 0) {
      const ul = el("ul");
      feedback.strengths.forEach((s) => ul.appendChild(el("li", "", s)));
      strengthsCol.appendChild(ul);
    } else {
      strengthsCol.appendChild(el("p", "feedback-note", "No specific strengths highlighted yet."));
    }

    const gapsCol = el("div", "feedback-section");
    gapsCol.appendChild(el("h4", "", "What to tighten"));
    if (feedback.gaps && feedback.gaps.length > 0) {
      const ul = el("ul");
      feedback.gaps.forEach((g) => ul.appendChild(el("li", "", g)));
      gapsCol.appendChild(ul);
    } else {
      gapsCol.appendChild(el("p", "feedback-note", "No major gaps noted for this answer."));
    }

    grid.appendChild(strengthsCol);
    grid.appendChild(gapsCol);
    box.appendChild(grid);

    const suggestion = el("div", "feedback-suggestion");
    const strongLabel = el("strong", "", "Next polish: ");
    suggestion.appendChild(strongLabel);
    suggestion.appendChild(document.createTextNode(feedback.suggestion));
    box.appendChild(suggestion);

    if (feedback.follow_up_question) {
      const followUp = el("div", "feedback-followup");
      const fuLabel = el("strong", "", "Likely follow-up: ");
      followUp.appendChild(fuLabel);
      followUp.appendChild(document.createTextNode(feedback.follow_up_question));
      box.appendChild(followUp);
    }

    container.appendChild(box);
  }

  function renderChecklistTab(analysis) {
    const { items, present_count, total_count } = analysis.checklist;
    const percent = total_count > 0 ? Math.round((present_count / total_count) * 100) : 0;

    $("checklistScoreText").textContent =
      present_count === total_count
        ? "All 4 essential README sections were detected."
        : `${present_count} of ${total_count} essential sections detected. Suggestions avoid inventing details about your project.`;
    $("checklistScorePill").textContent = `${percent}% complete`;
    $("checklistProgressBar").style.width = `${percent}%`;

    const grid = $("checklistItems");
    grid.textContent = "";

    items.forEach((item) => {
      const card = el(
        "article",
        `checklist-card ${item.present ? "checklist-card--present" : "checklist-card--missing"}`
      );

      const header = el("div", "checklist-card-header");
      header.appendChild(el("h3", "checklist-card-title", item.label));
      header.appendChild(
        el(
          "span",
          `status-badge ${item.present ? "status-badge--present" : "status-badge--missing"}`,
          item.present ? "Found" : "Missing"
        )
      );

      const evidence = el("p", "checklist-evidence", item.evidence);
      const suggestion = el("p", "checklist-suggestion", item.suggestion);

      card.appendChild(header);
      card.appendChild(evidence);
      card.appendChild(suggestion);
      grid.appendChild(card);
    });
  }

  // Event wiring
  function init() {
    fetchStatus();
    updateCharCount();

    $("readmeText").addEventListener("input", updateCharCount);
    $("readmeFile").addEventListener("change", (event) => {
      const file = event.target.files && event.target.files[0];
      handleFileSelect(file);
    });

    const dropZone = $("dropZone");
    ["dragenter", "dragover"].forEach((evt) => {
      dropZone.addEventListener(evt, (event) => {
        event.preventDefault();
        dropZone.classList.add("is-dragover");
      });
    });
    ["dragleave", "drop"].forEach((evt) => {
      dropZone.addEventListener(evt, (event) => {
        event.preventDefault();
        dropZone.classList.remove("is-dragover");
      });
    });
    dropZone.addEventListener("drop", (event) => {
      const file = event.dataTransfer && event.dataTransfer.files && event.dataTransfer.files[0];
      handleFileSelect(file);
    });

    $("clearFileBtn").addEventListener("click", clearSelectedFile);
    $("loadSampleBtn").addEventListener("click", loadSampleReadme);

    $("clearFormBtn").addEventListener("click", () => {
      $("projectName").value = "";
      $("readmeText").value = "";
      clearSelectedFile();
      clearFormError();
      clearGlobalAlert();
      updateCharCount();
    });

    $("analyzeForm").addEventListener("submit", (event) => {
      event.preventDefault();
      runAnalyze(false);
    });

    $("switchDemoBtn").addEventListener("click", () => {
      clearGlobalAlert();
      runAnalyze(true);
    });

    $("dismissAlertBtn").addEventListener("click", clearGlobalAlert);
    $("newProjectBtn").addEventListener("click", () => {
      clearGlobalAlert();
      switchScreen("input");
    });

    // Tab buttons + keyboard arrow navigation
    const tabButtons = Array.from(document.querySelectorAll(".tab-btn"));
    tabButtons.forEach((btn, idx) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
      btn.addEventListener("keydown", (event) => {
        if (event.key === "ArrowRight") {
          const next = tabButtons[(idx + 1) % tabButtons.length];
          next.focus();
          switchTab(next.dataset.tab);
        } else if (event.key === "ArrowLeft") {
          const prev = tabButtons[(idx - 1 + tabButtons.length) % tabButtons.length];
          prev.focus();
          switchTab(prev.dataset.tab);
        }
      });
    });

    document.querySelectorAll("[data-goto-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.gotoTab));
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
