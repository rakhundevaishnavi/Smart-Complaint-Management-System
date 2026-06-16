const showAdminAlert = (message, type = "success") => {
  const placeholder = document.getElementById("alertPlaceholder") || document.getElementById("flashMessages");
  if (!placeholder) return;
  placeholder.innerHTML = `<div class="alert alert-${type} alert-dismissible fade show" role="alert">${message}<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button></div>`;
};

const csrfToken = () => document.querySelector("meta[name='csrf-token']")?.content || "";
const csrfHeaders = (headers = {}) => ({ ...headers, "X-CSRFToken": csrfToken() });

const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  "\"": "&quot;",
  "'": "&#39;",
}[character]));

let allAdminComplaints = [];

const animateNumber = (element, value) => {
  if (!element) return;
  const target = Number(value) || 0;
  const start = Number(element.textContent) || 0;
  const duration = 450;
  const startedAt = performance.now();

  const step = (now) => {
    const progress = Math.min((now - startedAt) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    element.textContent = Math.round(start + (target - start) * eased);
    if (progress < 1) requestAnimationFrame(step);
  };

  requestAnimationFrame(step);
};

const complaintMatchesSearch = (complaint, search) => {
  if (!search) return true;
  const haystack = [
    complaint.complainant_name,
    complaint.contact_email,
    complaint.phone,
    complaint.location,
    complaint.title,
    complaint.category,
    complaint.priority,
    complaint.status,
  ].join(" ").toLowerCase();
  return haystack.includes(search.toLowerCase());
};

const renderAdminComplaints = () => {
  const tableBody = document.getElementById("manageTableBody");
  if (!tableBody) return;

  const search = document.getElementById("queueSearch")?.value.trim() || "";
  const visibleComplaints = allAdminComplaints.filter((complaint) => complaintMatchesSearch(complaint, search));
  const queueCount = document.getElementById("queueCount");
  if (queueCount) {
    queueCount.textContent = `${visibleComplaints.length} shown`;
  }
  tableBody.innerHTML = visibleComplaints.length
    ? visibleComplaints.map((complaint, index) => buildComplaintRow(complaint, index)).join("")
    : `<tr><td colspan="8"><div class="empty-state">No complaints match these filters.</div></td></tr>`;

  document.querySelectorAll(".update-status").forEach((button) => {
    button.addEventListener("click", async () => {
      const id = button.dataset.id;
      const statusSelect = document.querySelector(`select[data-status-id='${id}']`);
      const departmentSelect = document.querySelector(`select[data-department-id='${id}']`);
      const statusValue = statusSelect.value;
      const categoryValue = departmentSelect.value;
      button.disabled = true;
      button.textContent = "Saving";
      const updateResponse = await fetch(`/complaints/${id}`, {
        method: "PUT",
        headers: csrfHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ status: statusValue, category: categoryValue }),
        credentials: "same-origin",
      });
      const result = await updateResponse.json();
      if (updateResponse.ok) {
        showAdminAlert(result.message, "success");
        loadAdminComplaints();
      } else {
        button.disabled = false;
        button.textContent = "Save";
        showAdminAlert(result.error || "Update failed.", "danger");
      }
    });
  });
};

const adminStatusBadge = (status) => {
  const map = {
    pending: "warning",
    in_progress: "info",
    resolved: "success",
  };
  const badgeClass = map[status] || "dark";
  return `<span class="badge bg-${badgeClass}">${status.replace(/_/g, " ")}</span>`;
};

const adminPriorityBadge = (priority) => {
  const map = {
    high: "danger",
    medium: "warning",
    low: "secondary",
  };
  const badgeClass = map[priority] || "dark";
  return `<span class="badge bg-${badgeClass}">${priority}</span>`;
};

const buildComplaintRow = (complaint, index = 0) => {
  const departments = [
    "mess department",
    "it department",
    "maintenance",
    "academic",
    "facility",
    "general",
  ];
  return `
    <tr style="animation-delay: ${index * 35}ms">
      <td><strong>#${escapeHtml(complaint.user_id)}</strong></td>
      <td>
        <div>${escapeHtml(complaint.complainant_name || "")}</div>
        <div class="text-muted small">${escapeHtml(complaint.phone || "")}</div>
      </td>
      <td>${escapeHtml(complaint.title)}</td>
      <td>${escapeHtml(complaint.location || "")}</td>
      <td>
        <select class="form-select form-select-sm department-select" data-department-id="${escapeHtml(complaint.id)}">
          ${departments.map((department) => `<option value="${escapeHtml(department)}" ${complaint.category === department ? "selected" : ""}>${escapeHtml(department)}</option>`).join("")}
        </select>
      </td>
      <td>${adminPriorityBadge(escapeHtml(complaint.priority))}</td>
      <td>${adminStatusBadge(escapeHtml(complaint.status))}</td>
      <td>
        <div class="input-group input-group-sm">
          <select class="form-select" data-status-id="${escapeHtml(complaint.id)}">
            <option value="pending" ${complaint.status === "pending" ? "selected" : ""}>Pending</option>
            <option value="in_progress" ${complaint.status === "in_progress" ? "selected" : ""}>In Progress</option>
            <option value="resolved" ${complaint.status === "resolved" ? "selected" : ""}>Resolved</option>
          </select>
          <button class="btn btn-outline-secondary update-status" data-id="${escapeHtml(complaint.id)}" type="button">Save</button>
        </div>
      </td>
    </tr>
  `;
};

const renderRecentComplaints = (complaints) => {
  const tableBody = document.getElementById("recentComplaintTableBody");
  if (!tableBody) return;

  const recent = [...complaints].slice(0, 8);
  const recentCount = document.getElementById("recentCount");
  if (recentCount) {
    recentCount.textContent = `${recent.length} recent`;
  }

  tableBody.innerHTML = recent.length
    ? recent.map((complaint, index) => `
      <tr style="animation-delay: ${index * 35}ms">
        <td>${escapeHtml(complaint.title || "")}</td>
        <td>${escapeHtml(complaint.complainant_name || "")}</td>
        <td>${escapeHtml(complaint.category || "")}</td>
        <td>${adminPriorityBadge(escapeHtml(complaint.priority || ""))}</td>
        <td>${adminStatusBadge(escapeHtml(complaint.status || ""))}</td>
        <td>${complaint.created_at ? new Date(complaint.created_at).toLocaleString() : "-"}</td>
      </tr>
    `).join("")
    : `<tr><td colspan="6"><div class="empty-state">No complaints submitted yet.</div></td></tr>`;
};

const loadRecentComplaintsForDashboard = async () => {
  const response = await fetch("/complaints", { credentials: "same-origin" });
  if (!response.ok) {
    const recentCount = document.getElementById("recentCount");
    if (recentCount) recentCount.textContent = "Unavailable";
    return;
  }
  const data = await response.json();
  renderRecentComplaints(data.complaints || []);
};

const loadAdminComplaints = async () => {
  const refreshButton = document.getElementById("refreshQueueButton");
  if (refreshButton) {
    refreshButton.disabled = true;
    refreshButton.textContent = "Refreshing";
  }
  const category = document.getElementById("filterCategory")?.value || "";
  const status = document.getElementById("filterStatus")?.value || "";
  const priority = document.getElementById("filterPriority")?.value || "";
  const query = new URLSearchParams();
  if (category) query.set("category", category);
  if (status) query.set("status", status);
  if (priority) query.set("priority", priority);
  const response = await fetch(`/complaints?${query.toString()}`, { credentials: "same-origin" });
  if (!response.ok) {
    showAdminAlert("Please login as admin.", "warning");
    if (refreshButton) {
      refreshButton.disabled = false;
      refreshButton.textContent = "Refresh";
    }
    return;
  }
  const data = await response.json();
  allAdminComplaints = data.complaints;
  renderAdminComplaints();
  if (refreshButton) {
    refreshButton.disabled = false;
    refreshButton.textContent = "Refresh";
  }
};

const populateAdminDashboard = async () => {
  const response = await fetch("/analytics", { credentials: "same-origin" });
  if (!response.ok) {
    showAdminAlert("Failed to load analytics.", "warning");
    return;
  }
  const data = await response.json();
  const summary = data.summary;
  animateNumber(document.getElementById("adminTotalCount"), summary.total_complaints);
  animateNumber(document.getElementById("adminPendingCount"), summary.pending_complaints);
  animateNumber(document.getElementById("adminInProgressCount"), summary.in_progress_complaints);
  animateNumber(document.getElementById("adminResolvedCount"), summary.resolved_complaints);
  const total = Math.max(summary.total_complaints, 1);
  document.getElementById("pendingBar").style.width = `${(summary.pending_complaints / total) * 100}%`;
  document.getElementById("progressBar").style.width = `${(summary.in_progress_complaints / total) * 100}%`;
  document.getElementById("resolvedBar").style.width = `${(summary.resolved_complaints / total) * 100}%`;
  const categorySummary = Object.entries(data.by_category).map(([key, value]) => `${key}: ${value}`).join(" / ");
  document.getElementById("categorySummary").textContent = categorySummary || "No complaints yet.";
  const prioritySummary = Object.entries(data.by_priority).map(([key, value]) => `${key}: ${value}`).join(" / ");
  document.getElementById("prioritySummary").textContent = prioritySummary || "No complaints yet.";
};

if (document.getElementById("filterButton")) {
  document.getElementById("filterButton").addEventListener("click", loadAdminComplaints);
}

if (document.getElementById("refreshQueueButton")) {
  document.getElementById("refreshQueueButton").addEventListener("click", loadAdminComplaints);
}

if (document.getElementById("clearFiltersButton")) {
  document.getElementById("clearFiltersButton").addEventListener("click", () => {
    document.getElementById("filterCategory").value = "";
    document.getElementById("filterStatus").value = "";
    document.getElementById("filterPriority").value = "";
    document.getElementById("queueSearch").value = "";
    loadAdminComplaints();
  });
}

if (document.getElementById("queueSearch")) {
  document.getElementById("queueSearch").addEventListener("input", renderAdminComplaints);
}

if (document.getElementById("manageTableBody")) {
  loadAdminComplaints();
}

if (document.getElementById("adminTotalCount")) {
  populateAdminDashboard();
  loadRecentComplaintsForDashboard();
}
