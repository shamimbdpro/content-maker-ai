/** Render ElevenLabs Scribe-style transcript in the browser. */

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function countWords(scribe) {
  return (scribe.words || []).filter((w) => w.type === "word").length;
}

function renderScribeWords(scribe) {
  return (scribe.words || [])
    .map((word) => {
      if (word.type === "spacing") return " ";
      const tooltip = `${word.start.toFixed(2)}s – ${word.end.toFixed(2)}s`;
      return (
        `<span class="scribe-word" title="${escapeHtml(tooltip)}" ` +
        `data-start="${word.start}" data-end="${word.end}">${escapeHtml(word.text)}</span>`
      );
    })
    .join("");
}

function renderWordTable(scribe) {
  const rows = (scribe.words || [])
    .filter((w) => w.type === "word")
    .map(
      (w) =>
        `<tr><td>${escapeHtml(w.text)}</td><td>${w.start.toFixed(3)}</td>` +
        `<td>${w.end.toFixed(3)}</td><td>${w.type}</td></tr>`
    )
    .join("");

  return (
    `<table class="table scribe-table">` +
    `<thead><tr><th>Word</th><th>Start</th><th>End</th><th>Type</th></tr></thead>` +
    `<tbody>${rows || '<tr><td colspan="4">No words</td></tr>'}</tbody></table>`
  );
}

function renderScribeTranscript(container, scribe, options = {}) {
  const filename = options.filename || "scribe_transcript.json";
  const prob =
    scribe.language_probability != null
      ? `<span><b>Confidence:</b> ${(scribe.language_probability * 100).toFixed(1)}%</span>`
      : "";

  container.innerHTML = `
    <div class="scribe-panel">
      <div class="scribe-meta">
        <span><b>Language:</b> ${escapeHtml(scribe.language_code || "—")}</span>
        <span><b>Duration:</b> ${(scribe.audio_duration_secs || 0).toFixed(1)}s</span>
        <span><b>Words:</b> ${countWords(scribe)}</span>
        ${prob}
      </div>
      <div class="scribe-text">${escapeHtml(scribe.text || "")}</div>
      <div class="scribe-words">${renderScribeWords(scribe)}</div>
      <details class="scribe-details">
        <summary>Word timestamps</summary>
        ${renderWordTable(scribe)}
      </details>
      <details class="scribe-details">
        <summary>JSON (ElevenLabs Scribe format)</summary>
        <pre class="scribe-json"></pre>
      </details>
      <button type="button" class="btn secondary scribe-download">Download JSON</button>
    </div>
  `;

  const jsonText = JSON.stringify(scribe, null, 2);
  container.querySelector(".scribe-json").textContent = jsonText;
  container.querySelector(".scribe-download").addEventListener("click", () => {
    const blob = new Blob([jsonText], { type: "application/json" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
  });
}
