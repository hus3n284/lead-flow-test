API.requireLogin();
renderNavbar("profiles");

// The scoring rules a user can choose from.
// The backend will implement these same rule keys later.
const RULES = [
  {
    key: "no_website", label: "Business has no website",
    help: "Good for web and digital marketing agencies", params: []
  },
  {
    key: "rating_range", label: "Rating is within a range",
    help: "Average customer rating",
    params: [
      { name: "min", label: "from", type: "number", step: "0.1", def: 3.0 },
      { name: "max", label: "to", type: "number", step: "0.1", def: 4.5 }
    ]
  },
  {
    key: "min_reviews", label: "Has at least this many reviews",
    help: "Shows the business is active",
    params: [{ name: "value", label: "reviews", type: "number", step: "1", def: 50 }]
  },
  {
    key: "category_match", label: "Category matches",
    help: "For example restaurant or cafe",
    params: [{ name: "value", label: "category", type: "text", def: "restaurant" }]
  }
];

function renderRules() {
  document.getElementById("rulesContainer").innerHTML = RULES.map(rule => {
    const params = rule.params.map(p => `
      <span>${p.label}</span>
      <input type="${p.type}" step="${p.step || ""}" id="${rule.key}_${p.name}"
             value="${p.def}" class="${p.type === "text" ? "text-input" : ""}">`).join("");
    return `
      <div class="rule-row disabled" id="row_${rule.key}">
        <label class="rule-check">
          <input type="checkbox" id="check_${rule.key}" data-rule="${rule.key}">
          <span>${rule.label}<span class="rule-help">${rule.help}</span></span>
        </label>
        <div class="rule-inputs">
          ${params}
          <span>weight</span>
          <input type="number" min="1" max="100" value="20" id="${rule.key}_weight">
        </div>
      </div>`;
  }).join("");
}

function updateTotal() {
  let total = 0;
  RULES.forEach(rule => {
    if (document.getElementById("check_" + rule.key).checked)
      total += Number(document.getElementById(rule.key + "_weight").value) || 0;
  });
  document.getElementById("totalWeight").textContent =
    "Total weight of selected rules: " + total + " (weights are relative, they do not need to add up to 100)";
}

document.getElementById("rulesContainer").addEventListener("change", (e) => {
  const check = e.target.closest("input[data-rule]");
  if (check) {
    document.getElementById("row_" + check.dataset.rule)
      .classList.toggle("disabled", !check.checked);
  }
  updateTotal();
});
document.getElementById("rulesContainer").addEventListener("input", updateTotal);

function describeCriteria(criteria) {
  return criteria.map(c => {
    switch (c.rule) {
      case "no_website": return `No website (${c.weight})`;
      case "rating_range": return `Rating ${c.min}-${c.max} (${c.weight})`;
      case "min_reviews": return `${c.value}+ reviews (${c.weight})`;
      case "category_match": return `Category: ${c.value} (${c.weight})`;
      default: return `${c.rule} (${c.weight})`;
    }
  }).join("  |  ");
}

async function loadProfiles() {
  const list = document.getElementById("profileList");
  try {
    const profiles = await API.getProfiles();
    if (profiles.length === 0) {
      list.innerHTML = '<div class="empty">No profiles yet. Create your first one above.</div>';
      return;
    }
    list.innerHTML = profiles.map(p => `
      <div class="profile-item">
        <strong>${escapeHtml(p.name)}</strong>
        <div class="criteria">${escapeHtml(describeCriteria(p.criteria))}</div>
      </div>`).join("");
  } catch (err) {
    list.innerHTML = "";
    showPageMessage(err.message, "error");
  }
}

function buildCriteria() {
  const criteria = [];
  for (const rule of RULES) {
    if (!document.getElementById("check_" + rule.key).checked) continue;

    const weight = Number(document.getElementById(rule.key + "_weight").value);
    if (!(weight > 0)) throw new Error(`Weight for "${rule.label}" must be greater than 0`);

    const item = { rule: rule.key, weight };
    for (const p of rule.params) {
      const raw = document.getElementById(`${rule.key}_${p.name}`).value.trim();
      if (raw === "") throw new Error(`Please fill in "${p.label}" for "${rule.label}"`);
      item[p.name] = p.type === "number" ? Number(raw) : raw.toLowerCase();
    }
    if (rule.key === "rating_range" && item.min > item.max)
      throw new Error("Rating 'from' must not be higher than 'to'");

    criteria.push(item);
  }
  if (criteria.length === 0) throw new Error("Select at least one rule");
  return criteria;
}

document.getElementById("profileForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = e.target.querySelector("button");
  btn.disabled = true;
  try {
    const name = document.getElementById("profileName").value.trim();
    if (!name) throw new Error("Please enter a profile name");
    await API.saveProfile({ name, criteria: buildCriteria() });

    showPageMessage("Profile saved.", "success");
    document.getElementById("profileName").value = "";
    loadProfiles();
  } catch (err) {
    showPageMessage(err.message, "error");
  } finally {
    btn.disabled = false;
  }
});

renderRules();
updateTotal();
loadProfiles();