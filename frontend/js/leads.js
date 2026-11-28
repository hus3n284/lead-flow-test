API.requireLogin();
renderNavbar("leads");

let currentLeads = [];
let selectedLeadId = null;

// Local date as YYYY-MM-DD, for comparing follow-up dates
function todayString() {
  const d = new Date();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${m}-${day}`;
}

// Earliest follow-up date among a lead's notes that is still set
function nextFollowUp(lead) {
  const dates = lead.notes.map(n => n.follow_up_date).filter(Boolean).sort();
  return dates.length ? dates[0] : null;
}

function statusLabel(s) {
  return s.charAt(0) + s.slice(1).toLowerCase();
}

function setupFilters() {
  document.getElementById("fStatus").innerHTML =
    '<option value="">All statuses</option>' +
    LEAD_STATUSES.map(s => `<option value="${s}">${statusLabel(s)}</option>`).join("");
}

function getFilters() {
  const filters = {
    search: document.getElementById("fSearch").value.trim(),
    status: document.getElementById("fStatus").value,
    minScore: document.getElementById("fScore").value
  };
  // Drop empty values so they are not sent to the server
  Object.keys(filters).forEach(k => { if (filters[k] === "") delete filters[k]; });
  return filters;
}

function renderLeads() {
  const body = document.getElementById("leadsBody");
  const count = document.getElementById("resultCount");

  if (currentLeads.length === 0) {
    count.textContent = "";
    body.innerHTML = '<tr><td colspan="6" class="empty">No leads found. Save some from the Discover page.</td></tr>';
    return;
  }

  count.textContent = currentLeads.length + " leads";
  const today = todayString();

  body.innerHTML = currentLeads.map(lead => {
    const b = lead.business;
    const follow = nextFollowUp(lead);
    const followHtml = follow
      ? `<span class="${follow < today ? "overdue" : ""}">${escapeHtml(follow)}${follow < today ? " (overdue)" : ""}</span>`
      : "-";
    const options = LEAD_STATUSES.map(s =>
      `<option value="${s}" ${s === lead.status ? "selected" : ""}>${statusLabel(s)}</option>`).join("");

    return `
      <tr>
        <td><strong>${escapeHtml(b.name)}</strong><br><span class="hint">${escapeHtml(b.category)}, ${escapeHtml(b.city)}</span></td>
        <td>${escapeHtml(b.phone) || "-"}</td>
        <td><span class="badge ${scoreClass(lead.score)}">${Math.round(lead.score)}</span></td>
        <td><select class="status-select" data-id="${lead.id}">${options}</select></td>
        <td>${followHtml}</td>
        <td><button class="btn btn-small btn-secondary" data-notes="${lead.id}">Notes (${lead.notes.length})</button></td>
      </tr>`;
  }).join("");
}

async function loadLeads() {
  try {
    currentLeads = await API.getLeads(getFilters());
    renderLeads();
    if (selectedLeadId !== null) renderNotesPanel();
  } catch (err) {
    document.getElementById("leadsBody").innerHTML = "";
    showPageMessage(err.message, "error");
  }
}

// ----- notes panel -----
function renderNotesPanel() {
  const lead = currentLeads.find(l => l.id === selectedLeadId);
  const panel = document.getElementById("notesPanel");
  if (!lead) { panel.style.display = "none"; return; }

  panel.style.display = "block";
  document.getElementById("notesTitle").textContent = "Notes: " + lead.business.name;
  document.getElementById("notesList").innerHTML = lead.notes.length === 0
    ? '<div class="empty">No notes yet.</div>'
    : lead.notes.map(n => `
        <div class="note-item">
          ${escapeHtml(n.text)}
          <div class="meta">${n.follow_up_date ? "Follow up: " + escapeHtml(n.follow_up_date) : "No follow-up date"}</div>
        </div>`).join("");
}

// ----- events -----
let searchTimer;
document.getElementById("fSearch").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(loadLeads, 300);   // wait until typing pauses
});
document.getElementById("fStatus").addEventListener("change", loadLeads);
document.getElementById("fScore").addEventListener("input", loadLeads);

document.getElementById("clearBtn").addEventListener("click", () => {
  document.getElementById("fSearch").value = "";
  document.getElementById("fStatus").value = "";
  document.getElementById("fScore").value = "";
  loadLeads();
});

// Change status
document.getElementById("leadsBody").addEventListener("change", async (e) => {
  const select = e.target.closest("select[data-id]");
  if (!select) return;
  try {
    await API.updateLeadStatus(Number(select.dataset.id), select.value);
    showPageMessage("Status updated.", "success");
    loadLeads();
  } catch (err) {
    showPageMessage(err.message, "error");
    loadLeads();
  }
});

// Open notes panel
document.getElementById("leadsBody").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-notes]");
  if (!btn) return;
  selectedLeadId = Number(btn.dataset.notes);
  renderNotesPanel();
  document.getElementById("notesPanel").scrollIntoView({ behavior: "smooth" });
});

document.getElementById("closeNotes").addEventListener("click", () => {
  selectedLeadId = null;
  document.getElementById("notesPanel").style.display = "none";
});

// Add note
document.getElementById("noteForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = document.getElementById("noteText").value.trim();
  if (!text || selectedLeadId === null) return;

  const btn = e.target.querySelector("button");
  btn.disabled = true;
  try {
    await API.addNote(selectedLeadId, text, document.getElementById("noteDate").value);
    document.getElementById("noteText").value = "";
    document.getElementById("noteDate").value = "";
    showPageMessage("Note added.", "success");
    await loadLeads();
  } catch (err) {
    showPageMessage(err.message, "error");
  } finally {
    btn.disabled = false;
  }
});

setupFilters();
loadLeads();