// Helpers shared by all pages.

// Prevents business names from injecting HTML into the page.
function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function scoreClass(score) {
  if (score >= 70) return "score-high";
  if (score >= 40) return "score-mid";
  return "score-low";
}

// Draws the top navigation bar. Pass the current page name to highlight it.
function renderNavbar(active) {
  const links = [
    ["discover", "Discover", "discover.html"],
    ["profiles", "Profiles", "profiles.html"],
    ["leads", "Leads", "leads.html"],
    ["dashboard", "Dashboard", "dashboard.html"]
  ];
  const items = links.map(([key, label, href]) =>
    `<a href="${href}" class="${key === active ? "active" : ""}">${label}</a>`
  ).join("");

  document.getElementById("navbar").innerHTML = `
    <div class="navbar">
      <span class="brand">LeadFlow</span>
      <nav>${items}<a href="#" id="logoutLink">Logout</a></nav>
    </div>`;

  document.getElementById("logoutLink").addEventListener("click", (e) => {
    e.preventDefault();
    API.logout();
  });
}

function showPageMessage(text, type) {
  const box = document.getElementById("message");
  if (!box) return;
  box.textContent = text;
  box.className = "message " + type;
  if (type === "success") setTimeout(() => (box.className = "message"), 2500);
}