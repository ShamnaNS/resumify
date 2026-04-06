// ===== State =====
let resumeText = "";
let fileId = null;
let lastAnalysisData = null;
let hasResults = false;
let hasRegen = false;

// ===== DOM Elements =====
const inputSection = document.getElementById("input-section");
const loadingSection = document.getElementById("loading-section");
const resultsSection = document.getElementById("results-section");
const regenSection = document.getElementById("regen-section");
const analyzeBtn = document.getElementById("analyze-btn");
const resetBtn = document.getElementById("reset-btn");
const resumeFileInput = document.getElementById("resume-file");
const uploadArea = document.getElementById("upload-area");
const pasteArea = document.getElementById("paste-area");
const resumeTextarea = document.getElementById("resume-text");
const jobDescTextarea = document.getElementById("job-description");
const fileInfo = document.getElementById("file-info");
const fileName = document.getElementById("file-name");
const wordCount = document.getElementById("word-count");
const removeFileBtn = document.getElementById("remove-file");
const errorBanner = document.getElementById("error-banner");
const errorMessage = document.getElementById("error-message");
const errorClose = document.getElementById("error-close");
const loadingTitle = document.getElementById("loading-title");
const loadingSubtitle = document.getElementById("loading-subtitle");

// Sidebar
const sidebar = document.getElementById("sidebar");
const navDashboard = document.getElementById("nav-dashboard");
const navResults = document.getElementById("nav-results");
const navRegen = document.getElementById("nav-regen");
const sidebarStatus = document.getElementById("sidebar-status");
const mobileMenuBtn = document.getElementById("mobile-menu-btn");

// ===== Sidebar Navigation =====
function showSection(section) {
    [inputSection, loadingSection, resultsSection, regenSection].forEach((s) =>
        s.classList.add("hidden")
    );
    section.classList.remove("hidden");

    // Update sidebar active state
    document.querySelectorAll(".nav-item").forEach((n) => n.classList.remove("active"));
    if (section === inputSection) navDashboard.classList.add("active");
    else if (section === resultsSection) navResults.classList.add("active");
    else if (section === regenSection) navRegen.classList.add("active");

    // Close mobile sidebar
    sidebar.classList.remove("open");

    // Scroll main content to top
    document.querySelector(".main-content").scrollTo({ top: 0, behavior: "smooth" });
}

function updateSidebarState() {
    navResults.disabled = !hasResults;
    navRegen.disabled = !hasRegen;
}

function setStatus(text) {
    sidebarStatus.innerHTML = `<span class="status-dot"></span> ${text}`;
}

// Sidebar nav clicks
navDashboard.addEventListener("click", () => showSection(inputSection));
navResults.addEventListener("click", () => { if (hasResults) showSection(resultsSection); });
navRegen.addEventListener("click", () => { if (hasRegen) showSection(regenSection); });

// Mobile menu toggle
mobileMenuBtn.addEventListener("click", () => sidebar.classList.toggle("open"));

// Close sidebar when clicking outside on mobile
document.addEventListener("click", (e) => {
    if (window.innerWidth <= 900 && sidebar.classList.contains("open")) {
        if (!sidebar.contains(e.target) && e.target !== mobileMenuBtn && !mobileMenuBtn.contains(e.target)) {
            sidebar.classList.remove("open");
        }
    }
});

// ===== Toggle Upload / Paste =====
document.querySelectorAll(".toggle-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".toggle-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const target = btn.dataset.target;
        uploadArea.classList.toggle("hidden", target !== "upload");
        pasteArea.classList.toggle("hidden", target !== "paste");
        validateForm();
    });
});

// ===== File Upload =====
uploadArea.addEventListener("click", (e) => {
    if (e.target === removeFileBtn || e.target.closest("#remove-file")) return;
    resumeFileInput.click();
});
uploadArea.addEventListener("dragover", (e) => { e.preventDefault(); uploadArea.classList.add("dragover"); });
uploadArea.addEventListener("dragleave", () => uploadArea.classList.remove("dragover"));
uploadArea.addEventListener("drop", (e) => {
    e.preventDefault(); uploadArea.classList.remove("dragover");
    if (e.dataTransfer.files[0]) handleFileUpload(e.dataTransfer.files[0]);
});
resumeFileInput.addEventListener("change", () => { if (resumeFileInput.files[0]) handleFileUpload(resumeFileInput.files[0]); });
removeFileBtn.addEventListener("click", (e) => { e.stopPropagation(); clearFile(); });

async function handleFileUpload(file) {
    const ext = file.name.split(".").pop().toLowerCase();
    if (!["pdf", "docx"].includes(ext)) { showError("Please upload a PDF or DOCX file."); return; }

    const formData = new FormData();
    formData.append("file", file);
    try {
        uploadArea.classList.add("has-file");
        document.querySelector(".upload-content").classList.add("hidden");
        fileInfo.classList.remove("hidden");
        fileName.textContent = file.name;
        wordCount.textContent = "Uploading...";

        const res = await fetch("/api/upload-resume", { method: "POST", body: formData });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Upload failed");

        resumeText = data.text_preview;
        fileId = data.file_id;
        wordCount.textContent = `${data.word_count} words`;
        setStatus("Resume uploaded");
        validateForm();
    } catch (err) { clearFile(); showError(err.message); }
}

function clearFile() {
    resumeText = ""; fileId = null; resumeFileInput.value = "";
    uploadArea.classList.remove("has-file");
    document.querySelector(".upload-content").classList.remove("hidden");
    fileInfo.classList.add("hidden");
    validateForm();
}

// ===== Form Validation =====
resumeTextarea.addEventListener("input", validateForm);
jobDescTextarea.addEventListener("input", validateForm);
function validateForm() {
    const isUpload = document.querySelector(".toggle-btn.active").dataset.target === "upload";
    const hasResume = isUpload ? resumeText.length > 0 : resumeTextarea.value.trim().length >= 50;
    const hasJD = jobDescTextarea.value.trim().length >= 50;
    analyzeBtn.disabled = !(hasResume && hasJD);
}

// ===== Analyze =====
analyzeBtn.addEventListener("click", runAnalysis);
async function runAnalysis() {
    const isUpload = document.querySelector(".toggle-btn.active").dataset.target === "upload";
    const resume = isUpload ? resumeText : resumeTextarea.value.trim();
    const jd = jobDescTextarea.value.trim();

    loadingTitle.textContent = "Analyzing your resume...";
    loadingSubtitle.textContent = "Comparing your resume against the job description";
    showSection(loadingSection);
    setStatus("Analyzing...");

    try {
        const res = await fetch("/api/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ resume_text: resume, job_description: jd, file_id: fileId }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Analysis failed");

        lastAnalysisData = { resume_text: resume, job_description: jd, detected_role: data.detected_role };
        hasResults = true;
        hasRegen = false;
        updateSidebarState();
        renderResults(data);
        showSection(resultsSection);
        setStatus("Analysis complete");
    } catch (err) { showSection(inputSection); showError(err.message); setStatus("Ready"); }
}

// ===== Render Results =====
function renderResults(data) {
    document.getElementById("detected-role").textContent = data.detected_role;
    document.getElementById("prompt-role").textContent = data.detected_role;

    animateScore("match-score", data.overall_match_score);
    animateScore("ats-score", data.ats_score.overall_score);
    animateScore("skill-score", Math.round(data.skill_gap.match_percentage));

    document.getElementById("summary-text").textContent = data.summary;

    renderChips("matched-skills", data.skill_gap.matched_skills, "matched");
    renderChips("missing-skills", data.skill_gap.missing_skills, "missing");
    renderChips("extra-skills", data.skill_gap.extra_skills, "extra");

    setBar("format", data.ats_score.format_score);
    setBar("keyword", data.ats_score.keyword_score);
    setBar("section", data.ats_score.section_score);

    const issuesEl = document.getElementById("ats-issues");
    issuesEl.innerHTML = data.ats_score.issues.length > 0
        ? '<h4>Issues Found</h4>' + data.ats_score.issues.map((i) => `<div class="issue-item">${esc(i)}</div>`).join("")
        : '<div class="issue-item" style="background:var(--success-light);color:#065f46;">No issues found!</div>';

    document.getElementById("keywords-list").innerHTML = data.keyword_suggestions
        .map((kw) => `<div class="keyword-row"><span class="keyword-name">${esc(kw.keyword)}</span><span class="badge ${kw.importance}">${kw.importance}</span><span>${esc(kw.context)}</span></div>`).join("");

    document.getElementById("recommendations-list").innerHTML = data.recommendations
        .map((rec) => `<div class="rec-card ${rec.priority}"><div class="rec-header"><span class="rec-category">${esc(rec.category)}</span><span class="badge ${rec.priority}">${rec.priority}</span></div><div class="rec-suggestion">${esc(rec.suggestion)}</div>${rec.example ? `<div class="rec-example">${esc(rec.example)}</div>` : ""}</div>`).join("");

    document.getElementById("strengths-list").innerHTML = data.strengths.map((s) => `<li>${esc(s)}</li>`).join("");

    document.querySelector(".regen-prompt-card").classList.remove("prompt-dismissed");
}

function animateScore(id, score) {
    const el = document.getElementById(id);
    const circle = el.querySelector(".score-fill");
    const valEl = el.querySelector(".score-value");
    const offset = 283 - (score / 100) * 283;
    let color = score >= 70 ? "var(--success)" : score >= 40 ? "var(--warning)" : "var(--danger)";
    circle.style.stroke = color;
    setTimeout(() => { circle.style.strokeDashoffset = offset; }, 100);
    let cur = 0;
    const step = Math.max(1, Math.floor(score / 40));
    const timer = setInterval(() => { cur += step; if (cur >= score) { cur = score; clearInterval(timer); } valEl.textContent = cur; }, 25);
}

function renderChips(id, skills, type) {
    const el = document.getElementById(id);
    el.innerHTML = skills.length === 0
        ? '<span style="color:var(--gray-400);font-size:0.8rem;">None</span>'
        : skills.map((s) => `<span class="chip ${type}">${esc(s)}</span>`).join("");
}

function setBar(prefix, score) {
    const fill = document.getElementById(`${prefix}-bar`);
    const val = document.getElementById(`${prefix}-val`);
    fill.style.background = score >= 70 ? "var(--success)" : score >= 40 ? "var(--warning)" : "var(--danger)";
    setTimeout(() => { fill.style.width = `${score}%`; }, 100);
    val.textContent = score;
}

// ===== Reset =====
resetBtn.addEventListener("click", () => {
    showSection(inputSection);
    lastAnalysisData = null; hasResults = false; hasRegen = false;
    updateSidebarState(); setStatus("Ready");
    document.querySelectorAll(".score-fill").forEach((c) => { c.style.strokeDashoffset = 283; });
    document.querySelectorAll(".score-value").forEach((v) => { v.textContent = "0"; });
});

// ===== Regen Prompt =====
document.getElementById("regen-yes-btn").addEventListener("click", runRegeneration);
document.getElementById("regen-no-btn").addEventListener("click", () => {
    document.querySelector(".regen-prompt-card").classList.add("prompt-dismissed");
});

// ===== Regeneration =====
async function runRegeneration() {
    if (!lastAnalysisData) { showError("Please analyze a resume first."); return; }

    loadingTitle.textContent = "Regenerating your resume...";
    loadingSubtitle.textContent = `Tailoring content for ${lastAnalysisData.detected_role}`;
    showSection(loadingSection);
    setStatus("Regenerating...");

    try {
        const res = await fetch("/api/regenerate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(lastAnalysisData),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Regeneration failed");

        renderRegenerated(data);
        hasRegen = true;
        updateSidebarState();
        showSection(regenSection);
        setStatus("Resume ready");
    } catch (err) { showSection(resultsSection); showError(err.message); setStatus("Analysis complete"); }
}

function renderRegenerated(data) {
    document.getElementById("regen-role").textContent = data.detected_role;
    document.getElementById("regen-resume-text").textContent = data.regenerated_resume;
    document.getElementById("regen-improvements-list").innerHTML =
        data.improvements_made.map((item) => `<li>${esc(item)}</li>`).join("");
}

// ===== Back =====
document.getElementById("regen-back-btn").addEventListener("click", () => showSection(resultsSection));
document.getElementById("regen-back-btn-bottom").addEventListener("click", () => showSection(resultsSection));

// ===== Downloads =====
document.getElementById("download-txt-btn").addEventListener("click", () => {
    const text = document.getElementById("regen-resume-text").textContent;
    if (!text) return;
    downloadBlob(new Blob([text], { type: "text/plain;charset=utf-8" }), "resume.txt");
});

document.getElementById("download-pdf-btn").addEventListener("click", async () => {
    if (!lastAnalysisData) return;
    const btn = document.getElementById("download-pdf-btn");
    const orig = btn.textContent;
    btn.textContent = "Generating..."; btn.disabled = true;
    try {
        const res = await fetch("/api/download-pdf", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify(lastAnalysisData),
        });
        if (!res.ok) { const err = await res.json(); throw new Error(err.detail || "PDF failed"); }
        downloadBlob(await res.blob(), "resume.pdf");
    } catch (err) { showError(err.message); }
    finally { btn.textContent = orig; btn.disabled = false; }
});

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = filename;
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// ===== Error =====
function showError(msg) {
    errorMessage.textContent = msg; errorBanner.classList.remove("hidden");
    setTimeout(() => errorBanner.classList.add("hidden"), 8000);
}
errorClose.addEventListener("click", () => errorBanner.classList.add("hidden"));

function esc(str) { const d = document.createElement("div"); d.textContent = str; return d.innerHTML; }
