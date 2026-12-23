const savedTheme = localStorage.getItem("theme") || "light";
document.documentElement.dataset.theme = savedTheme;

function toggleTheme() {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("theme", next);
}

function chartLabels(rows) {
  return rows.map((row) => row.label || "Unknown");
}

function chartValues(rows) {
  return rows.map((row) => row.value || 0);
}
