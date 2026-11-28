API.requireLogin();
renderNavbar("dashboard");

const COLORS = ["#2563eb", "#16a34a", "#d97706", "#dc2626", "#7c3aed", "#0891b2", "#db2777"];
const charts = {};   // keeps chart objects so they can be replaced on refresh

function statusLabel(s) {
  return s.charAt(0) + s.slice(1).toLowerCase();
}

function drawChart(canvasId, type, labels, values) {
  if (charts[canvasId]) charts[canvasId].destroy();

  const isDoughnut = type === "doughnut";
  charts[canvasId] = new Chart(document.getElementById(canvasId), {
    type,
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: isDoughnut ? COLORS : COLORS[0],
        borderWidth: isDoughnut ? 1 : 0,
        borderRadius: isDoughnut ? 0 : 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: isDoughnut, position: "bottom" } },
      scales: isDoughnut ? {} : {
        y: { beginAtZero: true, ticks: { precision: 0 } },
        x: { grid: { display: false } }
      }
    }
  });
}

async function loadDashboard() {
  try {
    const stats = await API.getStats();

    const converted = stats.by_status.CONVERTED || 0;
    const lost = stats.by_status.LOST || 0;

    document.getElementById("statTotal").textContent = stats.total;
    document.getElementById("statActive").textContent = stats.total - converted - lost;
    document.getElementById("statConverted").textContent = converted;
    document.getElementById("statRate").textContent = stats.conversion_rate + "%";

    const empty = stats.total === 0;
    document.getElementById("emptyState").style.display = empty ? "block" : "none";
    document.getElementById("chartGrid").style.display = empty ? "none" : "grid";
    if (empty) return;

    // Show statuses in pipeline order, skipping ones with zero leads
    const statuses = LEAD_STATUSES.filter(s => stats.by_status[s]);
    drawChart("statusChart", "doughnut",
      statuses.map(statusLabel), statuses.map(s => stats.by_status[s]));

    drawChart("categoryChart", "bar",
      Object.keys(stats.by_category), Object.values(stats.by_category));

    drawChart("cityChart", "bar",
      Object.keys(stats.by_city), Object.values(stats.by_city));
  } catch (err) {
    showPageMessage(err.message, "error");
  }
}

loadDashboard();