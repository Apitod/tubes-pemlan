// Asisten Wisata Nusantara — chat RAG dengan sitasi sumber dan katalog paket
(function () {
  "use strict";

  const messagesEl = document.getElementById("chat-messages");
  const formEl = document.getElementById("chat-form");
  const inputEl = document.getElementById("chat-input");
  const sendBtn = document.getElementById("chat-send");
  const errorBox = document.getElementById("chat-error");
  const subtitleEl = document.getElementById("chat-subtitle");
  const charCountEl = document.getElementById("char-count");
  const newChatBtn = document.getElementById("new-chat-btn");
  const statusPill = document.getElementById("assistant-status-pill");
  const modelLabel = document.getElementById("assistant-model-label");
  const reindexBtn = document.getElementById("reindex-btn");
  const reindexNote = document.getElementById("reindex-note");
  const docListEl = document.getElementById("doc-list");
  if (!messagesEl || !formEl || !inputEl) return;

  const welcomeHTML = messagesEl.innerHTML;
  let busy = false;
  let sessionId = makeSessionId();

  function makeSessionId() {
    try {
      if (window.crypto && crypto.randomUUID) return "rag-" + crypto.randomUUID();
    } catch (e) {}
    return "rag-" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function rupiah(value) {
    const n = Math.round(Number(value) || 0);
    return "Rp " + n.toLocaleString("id-ID");
  }

  function inlineFormat(s) {
    return s
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\[S(\d+)\]/g, '<span class="cite-ref">[S$1]</span>');
  }

  function formatAnswer(text) {
    const safe = esc(text || "").replace(/\r/g, "");
    const lines = safe.split("\n");
    let html = "";
    let inList = false;
    for (const raw of lines) {
      const line = raw.trim();
      if (/^([-*•])\s+/.test(line)) {
        if (!inList) { html += "<ul>"; inList = true; }
        html += "<li>" + inlineFormat(line.replace(/^([-*•])\s+/, "")) + "</li>";
        continue;
      }
      if (inList) { html += "</ul>"; inList = false; }
      if (!line) { html += '<div style="height:6px"></div>'; continue; }
      html += "<p>" + inlineFormat(line) + "</p>";
    }
    if (inList) html += "</ul>";
    return html;
  }

  function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function hideError() {
    errorBox.style.display = "none";
    errorBox.textContent = "";
  }

  function showError(message) {
    errorBox.textContent = message;
    errorBox.style.display = "block";
  }

  function appendUserMessage(question) {
    const article = document.createElement("article");
    article.className = "msg msg-user";
    article.innerHTML =
      '<div class="msg-avatar" aria-hidden="true">U</div>' +
      '<div class="msg-body"><div class="msg-meta"><strong>Anda</strong></div>' +
      '<div class="msg-content"><p>' + esc(question).replace(/\n/g, "<br>") + "</p></div></div>";
    messagesEl.appendChild(article);
    scrollToBottom();
  }

  function buildSources(data) {
    const citations = data.citations || [];
    if (!citations.length) return "";
    const used = citations.filter(c => c.used).length;
    const items = citations.map(c => {
      const title = esc(c.title) + (c.section ? " · " + esc(c.section) : "");
      return (
        '<div class="source-item">' +
          '<span class="source-badge">[' + esc(c.id) + ']</span>' +
          '<div class="source-head"><span class="source-title">' + title + '</span>' +
          '<span class="source-score">' + esc(Number(c.score || 0).toFixed(2)) + '</span></div>' +
          '<div class="source-snippet">' + esc(c.snippet || "") + "</div>" +
          '<div class="source-meta">' + esc(c.source) + (c.used ? " · dirujuk dalam jawaban" : " · konteks terambil") + "</div>" +
        "</div>"
      );
    }).join("");
    const meta = used ? used + " dari " + citations.length + " sumber dirujuk" : citations.length + " sumber terambil";
    return (
      '<div class="msg-sources"><div class="msg-section-label"><span>Sumber jawaban</span><span>' + meta + "</span></div>" +
      '<div class="source-list">' + items + "</div></div>"
    );
  }

  function buildPackages(data) {
    const packages = data.packages || [];
    if (!packages.length) return "";
    const cards = packages.map(p => (
      '<div class="pkg-card">' +
        '<div class="pkg-name">' + esc(p.name) + "</div>" +
        '<div class="pkg-meta">' + esc(p.destination_name) + " · " + esc(p.duration_days) + " hari · kapasitas " + esc(p.capacity) + "</div>" +
        '<div class="pkg-price">' + rupiah(p.price_with_tax) + " / peserta</div>" +
        '<div class="pkg-meta">sudah termasuk pajak 5%</div>' +
        '<a class="pkg-link" href="/bookings">Pesan paket →</a>' +
      "</div>"
    )).join("");
    return (
      '<div class="msg-packages"><div class="msg-section-label"><span>Paket wisata terkait</span><span>' + packages.length + " paket</span></div>" +
      '<div class="pkg-grid">' + cards + "</div></div>"
    );
  }

  function appendAssistantMessage(data) {
    const modeLabel = data.mode === "llm" ? "OpenCode Go"
      : data.mode === "fallback" ? "Fallback dokumen" : "Tidak ada konteks";
    const notice = data.notice ? '<div class="msg-notice">' + esc(data.notice) + "</div>" : "";
    const article = document.createElement("article");
    article.className = "msg msg-assistant";
    article.innerHTML =
      '<div class="msg-avatar" aria-hidden="true">AN</div>' +
      '<div class="msg-body">' +
        '<div class="msg-meta"><strong>Asisten Wisata</strong>' +
        "<span>" + esc(modeLabel) + " · " + esc(data.latency_ms || 0) + " ms</span></div>" +
        '<div class="msg-content">' + formatAnswer(data.answer) + "</div>" +
        notice + buildSources(data) + buildPackages(data) +
      "</div>";
    messagesEl.appendChild(article);
    scrollToBottom();
  }

  function appendTyping() {
    const article = document.createElement("article");
    article.className = "msg msg-assistant";
    article.id = "typing-msg";
    article.innerHTML =
      '<div class="msg-avatar" aria-hidden="true">AN</div>' +
      '<div class="msg-body"><div class="msg-meta"><strong>Asisten Wisata</strong><span>mencari konteks…</span></div>' +
      '<div class="typing-bubble" role="status" aria-label="Sedang menyusun jawaban">' +
      "<i></i><i></i><i></i><span class=\"typing-label\">Mencari dokumen &amp; menyusun jawaban…</span></div></div>";
    messagesEl.appendChild(article);
    scrollToBottom();
  }

  function removeTyping() {
    const typing = document.getElementById("typing-msg");
    if (typing) typing.remove();
  }

  function setBusy(state) {
    busy = state;
    sendBtn.disabled = state;
    inputEl.disabled = state;
    sendBtn.textContent = state ? "Mencari…" : "Tanya";
    subtitleEl.textContent = state ? "Mencari dokumen & menyusun jawaban…" : "Siap menjawab dari dokumen pariwisata";
  }

  async function sendQuestion(rawQuestion) {
    const question = (rawQuestion || "").trim();
    if (busy || question.length < 3) return;
    hideError();
    appendUserMessage(question);
    inputEl.value = "";
    updateComposer();
    setBusy(true);
    appendTyping();
    try {
      const res = await fetch("/api/assistant/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question, top_k: 4, session_id: sessionId })
      });
      let data = null;
      try { data = await res.json(); } catch (e) {}
      if (!res.ok) {
        const detail = data && data.detail ? (typeof data.detail === "string" ? data.detail : "Validasi permintaan gagal") : "HTTP " + res.status;
        throw new Error(detail);
      }
      removeTyping();
      appendAssistantMessage(data);
    } catch (err) {
      removeTyping();
      showError("Gagal mendapatkan jawaban: " + (err && err.message ? err.message : "kesalahan tidak diketahui") + ". Coba lagi.");
    } finally {
      setBusy(false);
      inputEl.focus();
    }
  }

  function updateComposer() {
    const len = inputEl.value.length;
    charCountEl.textContent = len + "/1000";
    inputEl.style.height = "auto";
    inputEl.style.height = Math.min(120, Math.max(42, inputEl.scrollHeight)) + "px";
  }

  inputEl.addEventListener("input", updateComposer);
  inputEl.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      formEl.requestSubmit();
    }
  });
  formEl.addEventListener("submit", function (e) {
    e.preventDefault();
    sendQuestion(inputEl.value);
  });
  messagesEl.addEventListener("click", function (e) {
    const btn = e.target.closest(".suggestion");
    if (!btn || busy) return;
    const q = btn.getAttribute("data-question");
    if (q) sendQuestion(q);
  });
  newChatBtn.addEventListener("click", function () {
    if (busy) return;
    messagesEl.innerHTML = welcomeHTML;
    sessionId = makeSessionId();
    hideError();
    inputEl.value = "";
    updateComposer();
    inputEl.focus();
  });

  async function loadStatus() {
    try {
      const res = await fetch("/api/assistant/status");
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      const modeText = data.embedding_mode === "embedding" ? "embedding" : "lexical";
      modelLabel.textContent = data.llm_model + " · " + modeText;
      statusPill.title = "Model jawaban: " + data.llm_model + " · Embedding: " + data.embed_model + (data.llm_configured ? "" : " · API key belum diatur");
      document.getElementById("doc-count").textContent = data.document_count;
      document.getElementById("chunk-count").textContent = data.chunk_count;
      document.getElementById("index-mode").textContent = modeText;
      document.getElementById("llm-model").textContent = data.llm_model;
      document.getElementById("embed-model").textContent = data.embed_model;
      const docs = data.documents || [];
      docListEl.innerHTML = docs.map(d =>
        '<div class="doc-row"><span class="doc-title" title="' + esc(d.title) + '">' + esc(d.title) + "</span>" +
        '<span class="doc-kind">' + esc(d.chunks) + " potongan</span></div>"
      ).join("");
      reindexNote.textContent = "Indeks terakhir: " + (data.last_indexed || "—") +
        ". Letakkan artikel .md/.txt di backend/assistant/knowledge lalu indeks ulang.";
      if (reindexNote.dataset.busy !== "1") {
        reindexNote.textContent = "Indeks terakhir: " + (data.last_indexed || "—") +
          ". Tambahkan artikel .md/.txt di backend/assistant/knowledge lalu indeks ulang.";
      }
    } catch (err) {
      modelLabel.textContent = "Status tidak tersedia";
      statusPill.title = err.message;
    }
  }

  reindexBtn.addEventListener("click", async function () {
    reindexBtn.disabled = true;
    reindexBtn.textContent = "Mengindeks ulang…";
    reindexNote.dataset.busy = "1";
    try {
      const res = await fetch("/api/assistant/reindex", { method: "POST" });
      if (!res.ok) throw new Error("HTTP " + res.status);
      await loadStatus();
      reindexNote.dataset.busy = "";
      reindexNote.textContent = "Indeks berhasil diperbarui: " + document.getElementById("chunk-count").textContent + " potongan teks.";
    } catch (err) {
      reindexNote.dataset.busy = "";
      showError("Gagal mengindeks ulang: " + err.message);
    } finally {
      reindexBtn.disabled = false;
      reindexBtn.textContent = "Indeks ulang dokumen";
    }
  });

  updateComposer();
  loadStatus();
})();
