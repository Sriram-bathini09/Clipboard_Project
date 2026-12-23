const base = "/Clipboard_Project/";
const page = document.getElementById("page");
const sidebar = document.getElementById("sidebar");
const sidebarToggle = document.getElementById("sidebarToggle");
const themeToggle = document.getElementById("themeToggle");
const themeIcon = document.getElementById("themeIcon");
const searchInput = document.getElementById("searchInput");

const sampleItems = [
  { id: 1, category: "Text", title: "Project notes", content: "Organize clipboard items into a clear local-first workspace.", pinned: true, type: "text" },
  { id: 2, category: "URL", title: "Documentation", content: "https://github.com/Sriram-bathini09/Clipboard_Project", pinned: false, type: "text" },
  { id: 3, category: "Code", title: "Python entry point", content: "py main.py\n\nStart the Smart Clipboard desktop application.", pinned: false, type: "text" },
  { id: 4, category: "Image", title: "Clipboard image", content: "3 screenshot items stored locally", pinned: false, type: "image" },
];

const storedItems = localStorage.getItem("smartClipboardDemoItems");
let items = sampleItems;
try {
  items = storedItems ? JSON.parse(storedItems) : sampleItems;
  if (!Array.isArray(items)) items = sampleItems;
} catch {
  items = sampleItems;
}
let currentPage = "dashboard";

function saveItems() {
  localStorage.setItem("smartClipboardDemoItems", JSON.stringify(items));
}

function icon(path) {
  return `<img src="${base}assets/icons/${path}" alt="" />`;
}

function applyTheme(theme) {
  const light = theme === "light";
  document.documentElement.classList.toggle("light", light);
  themeIcon.src = `${base}assets/icons/${light ? "sun.svg" : "moon.svg"}`;
  localStorage.setItem("smartClipboardTheme", theme);
}

const savedTheme = localStorage.getItem("smartClipboardTheme");
applyTheme(savedTheme || "dark");

function navigate(name) {
  currentPage = name;
  document.querySelectorAll(".nav-item").forEach((button) => {
    button.classList.toggle("active", button.dataset.page === name);
  });
  if (name === "dashboard") renderDashboard();
  if (name === "clipboard") renderClipboard();
  if (name === "images") renderImages();
  if (name === "assistant") renderAssistant();
  if (name === "analytics") renderAnalytics();
  if (name === "favorites") renderClipboard(true);
  if (name === "settings") renderSettings();
}

function pageHeader(title, subtitle, action = "") {
  return `<div class="page-header"><div><h1>${title}</h1><p>${subtitle}</p></div>${action}</div>`;
}

function renderDashboard() {
  const textCount = items.filter((item) => item.type === "text").length;
  const imageCount = items.filter((item) => item.type === "image").length;
  page.innerHTML = `
    ${pageHeader("Good afternoon", "Your clipboard activity at a glance")}
    <div class="metrics">
      <div class="card metric"><div class="metric-icon">⌘</div><strong>${items.length}</strong><span>Total Clips</span></div>
      <div class="card metric"><div class="metric-icon">T</div><strong>${textCount}</strong><span>Text Items</span></div>
      <div class="card metric"><div class="metric-icon">▧</div><strong>${imageCount}</strong><span>Images</span></div>
      <div class="card metric"><div class="metric-icon">↗</div><strong>${items.filter((item) => item.category === "URL").length}</strong><span>Links</span></div>
      <div class="card metric"><div class="metric-icon">&lt;/&gt;</div><strong>${items.filter((item) => item.category === "Code").length}</strong><span>Code</span></div>
      <div class="card metric"><div class="metric-icon">★</div><strong>${items.filter((item) => item.pinned).length}</strong><span>Favorites</span></div>
    </div>
    <div class="dashboard-grid">
      <section class="card dashboard-panel"><h2 class="panel-title">Recent Activity</h2>${items.slice(0, 5).map((item) => `
        <div class="activity-row"><span class="activity-tag">${item.category}</span><span>${item.title}</span></div>`).join("") || '<div class="empty-state"><strong>Nothing here yet</strong></div>'}</section>
      <section class="card dashboard-panel insight-card"><h2 class="panel-title">AI Insights</h2><p>${items.length ? "Text and code are the most useful items in your recent clipboard history." : "Copy text or an image to begin generating insights."}</p><button class="primary-button" data-go="assistant">Open AI Assistant</button></section>
    </div>`;
  page.querySelector("[data-go]")?.addEventListener("click", () => navigate("assistant"));
}

function clearDialog() {
  const dialog = document.createElement("dialog");
  dialog.innerHTML = `<h2>Clear clipboard history?</h2><p>This permanently removes all text, image, and favorite items. Application settings will not be deleted.</p><div class="dialog-actions"><button class="secondary-button" value="cancel">Cancel</button><button class="danger-button" value="confirm">Confirm</button></div>`;
  document.body.appendChild(dialog);
  dialog.showModal();
  dialog.querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
    if (button.value === "confirm") {
      items = [];
      saveItems();
      navigate(currentPage === "favorites" ? "favorites" : "clipboard");
    }
    dialog.close();
    dialog.remove();
  }));
}

function filteredItems(favorites = false) {
  const query = searchInput.value.trim().toLowerCase();
  return items.filter((item) => (!favorites || item.pinned) && (!query || `${item.title} ${item.category} ${item.content}`.toLowerCase().includes(query)));
}

function renderClipboard(favorites = false) {
  const visible = filteredItems(favorites);
  const clearAction = items.length ? `<button class="danger-button" id="clearAll">${icon("trash.svg")}Clear All</button>` : "";
  page.innerHTML = `
    ${pageHeader(favorites ? "Favorites" : "Clipboard History", favorites ? "Pinned clipboard items" : "Search and manage your clipboard history", clearAction)}
    <div class="toolbar">
      <input id="clipSearch" type="search" placeholder="Search clips" value="${searchInput.value}" />
      <select><option>All categories</option><option>Text</option><option>URL</option><option>Code</option><option>Image</option></select>
      <select><option>Newest</option><option>Oldest</option><option>Favorites</option></select>
    </div>
    <div class="clipboard-layout">
      <div class="clip-grid">${visible.length ? visible.map((item) => `
        <article class="card clip-card" data-id="${item.id}"><span class="tag">${item.category.toUpperCase()}</span><h3>${item.title}</h3><p>${item.content}</p></article>`).join("") : `<div class="empty-state"><div><strong>${favorites ? "No favorites yet." : "Your clipboard is empty. Copy something to get started."}</strong><span>${favorites ? "Pin a clipboard item to keep it here." : "Clipboard items will appear here automatically."}</span></div></div>`}</div>
      <aside class="card preview-card"><span class="tag">PREVIEW</span><h2 class="panel-title">Select a clip</h2><p>Choose an item to preview, copy, or pin it.</p><div class="preview-actions"><button class="secondary-button">Copy</button><button class="secondary-button">Pin</button></div></aside>
    </div>`;
  document.getElementById("clearAll")?.addEventListener("click", clearDialog);
  document.getElementById("clipSearch")?.addEventListener("input", (event) => {
    searchInput.value = event.target.value;
    renderClipboard(favorites);
  });
  page.querySelectorAll(".clip-card").forEach((card) => card.addEventListener("click", () => {
    const item = items.find((entry) => entry.id === Number(card.dataset.id));
    if (!item) return;
    const preview = page.querySelector(".preview-card");
    preview.querySelector(".tag").textContent = item.category.toUpperCase();
    preview.querySelector("h2").textContent = item.title;
    preview.querySelector("p").textContent = item.content;
  }));
}

function renderImages() {
  page.innerHTML = `${pageHeader("Image Gallery", "Stored images from your clipboard")}<div class="gallery-grid">${items.filter((item) => item.type === "image").map((item) => `<article class="card gallery-card"><div class="image-placeholder">▧</div><strong>${item.title}</strong></article>`).join("") || '<div class="empty-state"><div><strong>No images yet.</strong><span>Copy an image to add it to the gallery.</span></div></div>'}</div>`;
}

function renderAssistant() {
  page.innerHTML = `
    ${pageHeader("AI Assistant", "Use a configured OpenAI-compatible backend")}
    <div class="assistant-layout">
      <aside class="card assistant-side"><h2 class="panel-title">Conversations</h2><button class="secondary-button">+ New chat</button></aside>
      <section class="card assistant-main"><div class="chat"><div class="chat-message">Ask a question about your clipboard workspace.</div></div><div class="chat-input"><input id="assistantInput" placeholder="Ask about your selected clipboard..." /><button class="primary-button" id="assistantSend">Send</button></div></section>
      <aside class="card assistant-context"><h2 class="panel-title">Context</h2><p>Select clipboard items to add context to an AI request.</p></aside>
    </div>`;
  document.getElementById("assistantSend").addEventListener("click", () => {
    const input = document.getElementById("assistantInput");
    if (!input.value.trim()) return;
    const chat = page.querySelector(".chat");
    chat.insertAdjacentHTML("beforeend", `<div class="chat-message user">${input.value.replace(/[<>&]/g, "")}</div>`);
    input.value = "";
  });
}

function renderAnalytics() {
  const categories = ["Text", "URL", "Code", "Image"];
  page.innerHTML = `
    ${pageHeader("Analytics", "Real usage from your local clipboard history")}
    <div class="analytics-grid">
      <div class="card metric"><strong>${items.length}</strong><span>Total Activity</span></div>
      <div class="card metric"><strong>${items.filter((item) => item.pinned).length}</strong><span>Favorites</span></div>
      <div class="card metric"><strong>${new Set(items.map((item) => item.category)).size}</strong><span>Categories</span></div>
    </div>
    <section class="card chart-card"><h2 class="panel-title">Category Distribution</h2>${categories.map((category) => {
      const count = items.filter((item) => item.category === category).length;
      const width = items.length ? (count / items.length) * 100 : 0;
      return `<div class="bar-row"><span>${category}</span><div class="bar-track"><div class="bar-fill" style="width:${width}%"></div></div><strong>${count}</strong></div>`;
    }).join("")}</section>`;
}

function settingRow(title, description, control) {
  return `<div class="card settings-row"><div class="settings-row-copy"><strong>${title}</strong><span>${description}</span></div>${control}</div>`;
}

function renderSettings() {
  const theme = document.documentElement.classList.contains("light") ? "Light" : "Dark";
  page.innerHTML = `
    ${pageHeader("Settings", "General and clipboard preferences")}
    <section class="settings-section"><h2>Appearance</h2>${settingRow("Theme", "Change the complete application appearance", `<div class="segment"><button data-theme="Dark" class="${theme === "Dark" ? "active" : ""}">Dark</button><button data-theme="Light" class="${theme === "Light" ? "active" : ""}">Light</button></div>`)}</section>
    <section class="settings-section"><h2>Clipboard Preferences</h2>
      ${settingRow("Clipboard monitoring", "Automatically capture text and images", '<button class="toggle active" aria-label="Clipboard monitoring"></button>')}
      ${settingRow("History limit", "Maximum number of clipboard records", '<select><option>500</option><option>100</option><option>1000</option></select>')}
      ${settingRow("Duplicate items", "Choose how repeated clipboard content is handled", '<select><option>Skip duplicates</option><option>Allow duplicates</option><option>Replace with newest</option></select>')}
    </section>
    <section class="settings-section"><h2>Privacy</h2>${settingRow("Clipboard sharing", "Require confirmation before selected content is sent to AI", '<button class="toggle active" aria-label="Clipboard sharing"></button>')}${settingRow("Clipboard history", "Delete all saved clips without changing settings", '<button class="danger-button" id="settingsClear">Clear clipboard history</button>')}</section>
    <section class="settings-section"><h2>About</h2>${settingRow("Smart Clipboard Manager", "Version 2.0 • Local-first desktop application", '<span>PySide6</span>')}</section>`;
  page.querySelectorAll("[data-theme]").forEach((button) => button.addEventListener("click", () => applyTheme(button.dataset.theme.toLowerCase())));
  page.querySelectorAll(".toggle").forEach((button) => button.addEventListener("click", () => button.classList.toggle("active")));
  document.getElementById("settingsClear")?.addEventListener("click", clearDialog);
}

document.querySelectorAll(".nav-item").forEach((button) => {
  button.addEventListener("click", () => {
    if (button.dataset.page) navigate(button.dataset.page);
  });
});

document.getElementById("sidebarLogo").addEventListener("click", () => navigate("dashboard"));
document.getElementById("settingsButton").addEventListener("click", () => navigate("settings"));
document.getElementById("notificationsButton").addEventListener("click", () => navigate("settings"));
sidebarToggle.addEventListener("click", () => {
  if (window.innerWidth <= 760) sidebar.classList.toggle("mobile-open");
  else sidebar.classList.toggle("collapsed");
});
themeToggle.addEventListener("click", () => {
  applyTheme(document.documentElement.classList.contains("light") ? "dark" : "light");
  if (currentPage === "settings") renderSettings();
});
searchInput.addEventListener("input", () => {
  if (currentPage === "favorites") renderClipboard(true);
  else if (currentPage === "clipboard") renderClipboard(false);
});
document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventEventDefault?.();
    event.preventDefault();
    searchInput.focus();
  }
});

navigate("dashboard");
