API.requireLogin();
renderNavbar("discover");

let currentResults = [];

// Fill the profile dropdown
async function loadProfiles() {
  const select = document.getElementById("profile");
  const profiles = await API.getProfiles();
  select.innerHTML = '<option value="">No profile (default scoring)</option>' +
    profiles.map(p => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)}</option>`).join("");
}

function renderResults() {
  const body = document.getElementById("resultsBody");
  const count = document.getElementById("resultCount");

  if (currentResults.length === 0) {
    count.textContent = "";
    body.innerHTML = '<tr><td colspan="8" class="empty">No businesses found. Try another industry or location.</td></tr>';
    return;
  }

  count.textContent = currentResults.length + " businesses found, best leads first";
  body.innerHTML = currentResults.map((b, i) => `
    <tr>
      <td><strong>${escapeHtml(b.name)}</strong></td>
      <td>${escapeHtml(b.category)}</td>
      <td>${escapeHtml(b.phone) || "-"}</td>
      <td>${b.website ? escapeHtml(b.website) : '<span class="badge score-mid">No website</span>'}</td>
      <td>${b.rating ?? "-"} (${b.review_count ?? 0})</td>
      <td><span class="badge ${scoreClass(b.score)}" style="cursor:help"
      title="${escapeHtml((b.breakdown || []).map(x => `${x.label}: ${x.points} pts (${x.reason})`).join("\n"))}">${Math.round(b.score)}</span></td>
      <td>${escapeHtml(b.source)}</td>
      <td><button class="btn btn-small" data-index="${i}">Save</button></td>
    </tr>`).join("");
}

document.getElementById("searchForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("searchBtn");
  const body = document.getElementById("resultsBody");

  btn.disabled = true;
  body.innerHTML = '<tr><td colspan="8" class="loading">Searching...</td></tr>';
  document.getElementById("message").className = "message";

  try {
    currentResults = await API.discover(
      document.getElementById("industry").value.trim(),
      document.getElementById("location").value.trim(),
      document.getElementById("profile").value
    );
    renderResults();
  } catch (err) {
    body.innerHTML = "";
    showPageMessage(err.message, "error");
  } finally {
    btn.disabled = false;
  }
});

// One listener for all Save buttons
document.getElementById("resultsBody").addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-index]");
  if (!btn) return;

  btn.disabled = true;
  try {
    await API.saveLead(currentResults[Number(btn.dataset.index)]);
    btn.textContent = "Saved";
    showPageMessage("Lead saved.", "success");
  } catch (err) {
    btn.disabled = false;
    showPageMessage(err.message, "error");
  }
});

loadProfiles();