const state = {
  projects: [],
  sessionsByProject: {},
  expandedProject: "",
  selectedProject: "",
  selectedSessionId: "",
  messages: [],
  openProjectMenu: "",
};

const elements = {
  apiStatusDot: document.querySelector("#apiStatusDot"),
  apiStatusText: document.querySelector("#apiStatusText"),
  projectList: document.querySelector("#tableList"),
  projectWorkspace: document.querySelector("#projectWorkspace"),
  chatWorkspace: document.querySelector("#chatWorkspace"),
  chatPanel: document.querySelector("#chatPanel"),
  selectedTableLabel: document.querySelector("#selectedTableLabel"),
  currentSessionLabel: document.querySelector("#currentSessionLabel"),
  tableMeta: document.querySelector("#tableMeta"),
  columnsOutput: document.querySelector("#columnsOutput"),
  sampleOutput: document.querySelector("#sampleOutput"),
  uploadModal: document.querySelector("#uploadModal"),
  modalUploadForm: document.querySelector("#modalUploadForm"),
  modalFileInput: document.querySelector("#modalFileInput"),
  modalUploadTableName: document.querySelector("#modalUploadTableName"),
  modalSheetName: document.querySelector("#modalSheetName"),
  chatForm: document.querySelector("#chatForm"),
  chatQuestion: document.querySelector("#chatQuestion"),
  chatOutput: document.querySelector("#chatOutput"),
  toast: document.querySelector("#toast"),
};

async function api(path, options = {}) {
  const response = await fetch(path, options);
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();

  if (!response.ok) {
    const message = payload && payload.detail ? payload.detail : `请求失败：${response.status}`;
    throw new Error(message);
  }

  return payload;
}

function setStatus(ok, text) {
  elements.apiStatusDot.classList.toggle("ok", ok);
  elements.apiStatusDot.classList.toggle("error", !ok);
  elements.apiStatusText.textContent = text;
}

function toast(message) {
  elements.toast.textContent = message;
  elements.toast.classList.add("show");
  window.clearTimeout(toast.timer);
  toast.timer = window.setTimeout(() => elements.toast.classList.remove("show"), 2600);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function renderTable(container, rows, columns = null) {
  if (!rows || rows.length === 0) {
    container.innerHTML = '<p class="empty-state">暂无数据</p>';
    return;
  }

  const headers = columns && columns.length ? columns : Object.keys(rows[0]);
  container.innerHTML = `
    <div class="table-scroll">
      <table>
        <thead>
          <tr>${headers.map((header) => `<th>${escapeHtml(header)}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (row) => `
                <tr>
                  ${headers.map((header) => `<td>${escapeHtml(row[header])}</td>`).join("")}
                </tr>
              `,
            )
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}

function renderProjects() {
  if (!state.projects.length) {
    elements.projectList.innerHTML = '<p class="empty-state">暂无项目。上传一张表格后会出现在这里。</p>';
    return;
  }

  elements.projectList.innerHTML = state.projects
    .map((project) => {
      const expanded = project === state.expandedProject;
      const active = project === state.selectedProject;
      const sessions = state.sessionsByProject[project] || [];
      const menuOpen = project === state.openProjectMenu;
      const sessionMarkup = expanded
        ? `
          <div class="nested-sessions">
            ${
              sessions.length
                ? sessions
                    .map(
                      (session) => `
                        <button class="session-row ${session.id === state.selectedSessionId ? "active" : ""}" type="button" data-session="${escapeHtml(session.id)}">
                          <span>${escapeHtml(session.title)}</span>
                          <small>${session.message_count} 条</small>
                        </button>
                      `,
                    )
                    .join("")
                : '<p class="nested-empty">暂无会话</p>'
            }
          </div>
        `
        : "";

      return `
        <div class="project-group ${active ? "active" : ""} ${menuOpen ? "menu-open" : ""}">
          <div class="project-row">
            <button class="project-toggle" type="button" data-project="${escapeHtml(project)}" aria-expanded="${expanded}">
              <svg class="file-icon" viewBox="0 0 18 18" aria-hidden="true">
                <path d="M5.25 2.25h5.1L14.25 6.15v8.1c0 .83-.67 1.5-1.5 1.5h-7.5c-.83 0-1.5-.67-1.5-1.5V3.75c0-.83.67-1.5 1.5-1.5Z"></path>
                <path d="M10.25 2.5v3.9h3.75"></path>
                <path d="M6.2 9.35h5.6"></path>
                <path d="M6.2 11.75h4.2"></path>
              </svg>
              <span class="project-title">${escapeHtml(project)}</span>
            </button>
            <div class="project-actions">
              <button class="project-menu-trigger" type="button" title="项目操作" aria-label="${escapeHtml(project)} 项目操作" data-project-menu="${escapeHtml(project)}">
                <svg viewBox="0 0 18 18" aria-hidden="true">
                  <circle cx="4.5" cy="9" r="1.1"></circle>
                  <circle cx="9" cy="9" r="1.1"></circle>
                  <circle cx="13.5" cy="9" r="1.1"></circle>
                </svg>
              </button>
              <button class="project-write" type="button" title="新建会话" aria-label="为 ${escapeHtml(project)} 新建会话" data-new-session="${escapeHtml(project)}">
                <svg viewBox="0 0 18 18" aria-hidden="true">
                  <path d="M4.2 12.9 3.75 15l2.1-.45 7.15-7.15-1.65-1.65L4.2 12.9Z"></path>
                  <path d="m10.85 6.25 1.65 1.65"></path>
                  <path d="M12.1 4.5c.45-.45 1.18-.45 1.63 0l.27.27c.45.45.45 1.18 0 1.63l-.7.7-1.9-1.9.7-.7Z"></path>
                  <path d="M7.2 15h7"></path>
                </svg>
              </button>
              ${
                menuOpen
                  ? `
                    <div class="project-menu" role="menu">
                      <button type="button" role="menuitem" data-rename-project="${escapeHtml(project)}">重命名项目</button>
                      <button type="button" role="menuitem" class="danger-menu-item" data-delete-project="${escapeHtml(project)}">删除项目</button>
                    </div>
                  `
                  : ""
              }
            </div>
          </div>
          ${sessionMarkup}
        </div>
      `;
    })
    .join("");
}

function renderChatHistory() {
  if (!state.selectedSessionId) {
    elements.chatWorkspace.classList.add("hidden-panel");
    elements.chatPanel.classList.add("hidden-panel");
    elements.currentSessionLabel.textContent = state.selectedProject ? "选择或创建一个会话后开始提问" : "先选择项目并创建会话";
    elements.chatOutput.innerHTML = '<p class="empty-state">点击左侧项目展开会话，或点击 ＋ 创建新会话。</p>';
    return;
  }

  elements.chatWorkspace.classList.remove("hidden-panel");
  elements.chatPanel.classList.remove("hidden-panel");
  const sessions = state.sessionsByProject[state.selectedProject] || [];
  const currentSession = sessions.find((session) => session.id === state.selectedSessionId);
  elements.currentSessionLabel.textContent = currentSession
    ? `${currentSession.title} · ${state.selectedProject}`
    : `当前会话 · ${state.selectedProject}`;

  if (!state.messages.length) {
    elements.chatOutput.innerHTML = '<p class="empty-state">这个会话还没有消息，试着问“有多少行？”或“按产品统计销售额”。</p>';
    return;
  }

  elements.chatOutput.innerHTML = state.messages
    .map((message) => {
      const payload = message.payload || {};
      const sql = payload.sql ? `<code class="sql-code">${escapeHtml(payload.sql)}</code>` : "";
      const resultId = `result-${message.id}`;
      const resultShell = message.role === "assistant" && payload.data ? `<div id="${resultId}" class="message-result"></div>` : "";
      return `
        <div class="message ${message.role}">
          <div class="message-role">${message.role === "user" ? "你" : "助手"}</div>
          <div class="message-body">
            <p>${escapeHtml(message.content)}</p>
            ${sql}
            ${resultShell}
          </div>
        </div>
      `;
    })
    .join("");

  for (const message of state.messages) {
    if (message.role !== "assistant" || !message.payload || !message.payload.data) continue;
    const container = document.querySelector(`#result-${CSS.escape(message.id)}`);
    if (container) {
      renderTable(container, message.payload.data, message.payload.columns);
    }
  }
}

function scrollToChat() {
  window.setTimeout(() => {
    elements.chatWorkspace.scrollIntoView({ behavior: "smooth", block: "start" });
    elements.chatQuestion.focus({ preventScroll: true });
  }, 80);
}

function openUploadModal() {
  elements.uploadModal.classList.remove("hidden-panel");
  window.setTimeout(() => elements.modalFileInput.focus(), 40);
}

function closeUploadModal() {
  elements.uploadModal.classList.add("hidden-panel");
  elements.modalUploadForm.reset();
}

async function checkHealth() {
  try {
    await api("/health");
    setStatus(true, "服务在线");
  } catch (error) {
    setStatus(false, "服务不可用");
  }
}

async function refreshProjects(keepSelection = true) {
  const result = await api("/api/excel/tables");
  state.projects = result.tables || [];

  if (!keepSelection || !state.projects.includes(state.selectedProject)) {
    state.selectedProject = state.projects[0] || "";
    state.expandedProject = "";
    state.selectedSessionId = "";
  }

  if (state.selectedProject) {
    await loadProject(state.selectedProject, { keepSession: false, expand: false, selectFirstSession: false });
  } else {
    clearProjectDetail();
    renderProjects();
  }
}

function clearProjectDetail() {
  elements.selectedTableLabel.textContent = "未选择项目";
  elements.tableMeta.innerHTML = "";
  elements.columnsOutput.innerHTML = "";
  elements.sampleOutput.innerHTML = '<p class="empty-state">上传一张表后查看样本。</p>';
  state.messages = [];
  renderChatHistory();
}

async function loadProject(project, options = {}) {
  const { keepSession = false, expand = true, selectFirstSession = false } = options;
  if (!project) return;

  const detail = await api(`/api/excel/table/${encodeURIComponent(project)}`);
  state.selectedProject = detail.table_name;
  if (expand) state.expandedProject = detail.table_name;

  elements.selectedTableLabel.textContent = `${detail.table_name} 项目`;
  elements.tableMeta.innerHTML = `
    <span class="meta-pill">${detail.row_count} 行</span>
    <span class="meta-pill">${detail.columns.length} 个字段</span>
  `;
  elements.columnsOutput.innerHTML = detail.columns
    .map((column) => `<span class="column-pill">${escapeHtml(column.name)} · ${escapeHtml(column.type)}</span>`)
    .join("");
  renderTable(elements.sampleOutput, detail.sample_data || []);

  await loadProjectSessions(detail.table_name, keepSession, selectFirstSession);
  renderProjects();
}

async function loadProjectSessions(project, keepSession = false, selectFirstSession = false) {
  const sessions = await api(`/api/chat/projects/${encodeURIComponent(project)}/sessions`);
  state.sessionsByProject[project] = sessions;

  const stillExists = sessions.some((session) => session.id === state.selectedSessionId);
  if (keepSession && stillExists) {
    await loadSession(state.selectedSessionId);
    return;
  }

  if (selectFirstSession) {
    state.selectedSessionId = sessions[0] ? sessions[0].id : "";
  } else {
    state.selectedSessionId = "";
  }

  if (state.selectedSessionId) {
    await loadSession(state.selectedSessionId);
  } else {
    state.messages = [];
    renderChatHistory();
  }
}

async function toggleProject(project) {
  state.openProjectMenu = "";
  if (state.expandedProject === project) {
    state.expandedProject = "";
    state.selectedProject = project;
    state.selectedSessionId = "";
    state.messages = [];
    await loadProject(project, { keepSession: false, expand: false, selectFirstSession: false });
    renderChatHistory();
    renderProjects();
    return;
  }

  await loadProject(project, { keepSession: false, expand: true, selectFirstSession: false });
}

async function createSession(project = state.selectedProject, showMessage = true) {
  state.openProjectMenu = "";
  if (!project) {
    toast("请先选择一个项目");
    return null;
  }

  if (state.selectedProject !== project) {
    await loadProject(project, { keepSession: false, expand: true, selectFirstSession: false });
  }

  const session = await api(`/api/chat/projects/${encodeURIComponent(project)}/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: null }),
  });
  state.selectedProject = project;
  state.expandedProject = project;
  state.selectedSessionId = session.id;
  if (showMessage) toast("已创建新会话");
  await loadProjectSessions(project, true, false);
  renderProjects();
  scrollToChat();
  return session;
}

async function loadSession(sessionId, options = {}) {
  const session = await api(`/api/chat/sessions/${encodeURIComponent(sessionId)}`);
  state.selectedSessionId = session.id;
  state.selectedProject = session.table_name;
  state.expandedProject = session.table_name;
  state.messages = session.messages || [];
  renderProjects();
  renderChatHistory();
  if (options.scroll) {
    scrollToChat();
  }
}

async function uploadProject(file, tableName, sheetName) {
  if (!file) {
    toast("请选择要上传的表格文件");
    return null;
  }

  const formData = new FormData();
  formData.append("file", file);
  if (tableName.trim()) {
    formData.append("table_name", tableName.trim());
  }
  if (sheetName.trim()) {
    formData.append("sheet_name", sheetName.trim());
  }

  const result = await api("/api/excel/upload", { method: "POST", body: formData });
  state.selectedProject = result.table_name;
  state.expandedProject = result.table_name;
  state.selectedSessionId = "";
  toast(`${result.message}，已创建为项目`);
  await refreshProjects(true);
  return result;
}

async function renameProject(project) {
  state.openProjectMenu = "";
  renderProjects();

  const nextName = window.prompt("输入新的项目名称", project);
  if (!nextName || nextName.trim() === project) {
    return;
  }

  const result = await api(`/api/excel/table/${encodeURIComponent(project)}/rename`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ new_table_name: nextName.trim() }),
  });

  const renamedProject = result.new_table_name;
  delete state.sessionsByProject[project];
  state.selectedProject = renamedProject;
  state.expandedProject = renamedProject;
  state.selectedSessionId = "";
  state.messages = [];
  toast(result.message);
  await refreshProjects(true);
}

async function deleteProject(project) {
  state.openProjectMenu = "";
  renderProjects();

  const confirmed = window.confirm(`删除项目 ${project}？该项目的数据表、会话和问答记录都会被删除。`);
  if (!confirmed) {
    return;
  }

  const result = await api(`/api/excel/table/${encodeURIComponent(project)}`, {
    method: "DELETE",
  });

  delete state.sessionsByProject[project];
  if (state.selectedProject === project) {
    state.selectedProject = "";
    state.expandedProject = "";
    state.selectedSessionId = "";
    state.messages = [];
  }
  toast(result.message);
  await refreshProjects(false);
}

async function handleModalUpload(event) {
  event.preventDefault();
  try {
    const result = await uploadProject(
      elements.modalFileInput.files[0],
      elements.modalUploadTableName.value,
      elements.modalSheetName.value,
    );
    if (result) {
      closeUploadModal();
    }
  } catch (error) {
    toast(error.message);
  }
}

async function handleChat(event) {
  event.preventDefault();
  const question = elements.chatQuestion.value.trim();
  if (!question) {
    toast("请输入一个问题");
    return;
  }
  if (!state.selectedProject) {
    toast("请先选择一个项目");
    return;
  }

  try {
    if (!state.selectedSessionId) {
      await createSession(state.selectedProject, false);
    }

    await api(`/api/chat/sessions/${encodeURIComponent(state.selectedSessionId)}/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, limit: 20 }),
    });
    elements.chatQuestion.value = "";
    await loadProjectSessions(state.selectedProject, true, false);
  } catch (error) {
    renderChatHistory();
    toast(error.message);
  }
}

document.querySelector("#openUploadModalBtn").addEventListener("click", openUploadModal);
document.querySelector("#closeUploadModalBtn").addEventListener("click", closeUploadModal);
document.querySelector("#refreshDetailBtn").addEventListener("click", () => loadProject(state.selectedProject).catch((error) => toast(error.message)));
document.querySelector("#loadSelectedBtn").addEventListener("click", () => loadProject(state.selectedProject).catch((error) => toast(error.message)));

elements.uploadModal.addEventListener("click", (event) => {
  if (event.target === elements.uploadModal) {
    closeUploadModal();
  }
});

elements.projectList.addEventListener("click", (event) => {
  const menuButton = event.target.closest("[data-project-menu]");
  if (menuButton) {
    const project = menuButton.dataset.projectMenu;
    state.openProjectMenu = state.openProjectMenu === project ? "" : project;
    renderProjects();
    return;
  }

  const renameButton = event.target.closest("[data-rename-project]");
  if (renameButton) {
    renameProject(renameButton.dataset.renameProject).catch((error) => toast(error.message));
    return;
  }

  const deleteButton = event.target.closest("[data-delete-project]");
  if (deleteButton) {
    deleteProject(deleteButton.dataset.deleteProject).catch((error) => toast(error.message));
    return;
  }

  const newSessionButton = event.target.closest("[data-new-session]");
  if (newSessionButton) {
    createSession(newSessionButton.dataset.newSession, true).catch((error) => toast(error.message));
    return;
  }

  const sessionButton = event.target.closest("[data-session]");
  if (sessionButton) {
    loadSession(sessionButton.dataset.session, { scroll: true }).catch((error) => toast(error.message));
    return;
  }

  const projectButton = event.target.closest("[data-project]");
  if (projectButton) {
    toggleProject(projectButton.dataset.project).catch((error) => toast(error.message));
  }
});

document.addEventListener("click", (event) => {
  if (!state.openProjectMenu) return;
  if (event.target.closest(".project-actions")) return;
  state.openProjectMenu = "";
  renderProjects();
});

document.querySelectorAll(".quick-actions button").forEach((button) => {
  button.addEventListener("click", () => {
    elements.chatQuestion.value = button.dataset.question;
    elements.chatQuestion.focus();
  });
});

elements.modalUploadForm.addEventListener("submit", handleModalUpload);
elements.chatForm.addEventListener("submit", handleChat);

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !elements.uploadModal.classList.contains("hidden-panel")) {
    closeUploadModal();
  }
});

checkHealth();
refreshProjects(false).catch((error) => {
  renderError(elements.sampleOutput, error);
  toast(error.message);
});
