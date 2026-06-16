const showAlert = (message, type = "success") => {
  const placeholder = document.getElementById("alertPlaceholder") || document.getElementById("flashMessages");
  if (!placeholder) return;
  placeholder.innerHTML = `<div class="alert alert-${type} alert-dismissible fade show" role="alert">${message}<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button></div>`;
};

// Flash message examples:
// registration success: showAlert("Registration successful.", "success");
// login failed: showAlert("Login failed. Please check your email and password.", "danger");
// complaint submitted: showAlert("Complaint submitted successfully.", "success");
// status updated is handled by admin.js for admin actions.

const formDataToJson = (formData) => {
  const data = {};
  formData.forEach((value, key) => {
    if (value instanceof File) return;
    data[key] = value;
  });
  return data;
};

const escapeHtml = (value) => {
  const text = String(value ?? "");
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
};

const classifyPreview = (title, description) => {
  const text = `${title} ${description}`.toLowerCase();
  if (["food", "mess"].some((word) => text.includes(word))) return "mess department";
  if (["wifi", "internet", "network", "connection", "speed"].some((word) => text.includes(word))) return "it department";
  if (["electricity", "fan", "power", "light", "socket"].some((word) => text.includes(word))) return "maintenance";
  if (["course", "subject", "timetable", "exam", "schedule"].some((word) => text.includes(word))) return "academic";
  if (["facility", "classroom", "library", "laboratory", "canteen"].some((word) => text.includes(word))) return "facility";
  return "general";
};

const priorityPreview = (category, title, description) => {
  const text = `${title} ${description}`.toLowerCase();
  if (["urgent", "immediately"].some((word) => text.includes(word))) return "high";
  if (text.includes("normal")) return "low";
  if (["maintenance", "it department", "mess department"].includes(category)) return "medium";
  return "low";
};

let studentComplaints = [];
let activeFilter = { type: "all", value: "all" };

const csrfToken = () => document.querySelector("meta[name='csrf-token']")?.content || "";
const csrfHeaders = (headers = {}) => ({ ...headers, "X-CSRFToken": csrfToken() });
const studentComplaintPath = "/student/complaint";

if (document.getElementById("registerForm")) {
  document.getElementById("registerForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = {
      username: document.getElementById("username").value,
      email: document.getElementById("email").value,
      password: document.getElementById("password").value,
      role: document.getElementById("role").value,
    };
    const adminSecret = document.getElementById("adminSecret");
    if (adminSecret) {
      data.admin_secret = adminSecret.value;
    }
    const response = await fetch("/register", {
      method: "POST",
      headers: csrfHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(data),
      credentials: "same-origin",
    });
    const result = await response.json();
    if (response.ok) {
      const loginPath = data.role === "admin" ? "/admin/login" : "/student/login";
      if (result.verification_url) {
        showAlert(`Account created. <a href="${result.verification_url}">Verify email</a> before login.`, "success");
        return;
      }
      showAlert("Account created. Redirecting to login...", "success");
      setTimeout(() => {
        window.location.href = loginPath;
      }, 800);
    } else {
      showAlert(result.error || "Registration failed.", "danger");
    }
  });
}

if (document.getElementById("loginForm")) {
  document.getElementById("loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = {
      email: document.getElementById("email").value,
      password: document.getElementById("password").value,
      role: document.getElementById("loginRole")?.value || "",
    };
    const response = await fetch("/login", {
      method: "POST",
      headers: csrfHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(data),
      credentials: "same-origin",
    });
    const result = await response.json();
    if (response.ok) {
      const destination = result.redirect_to || (result.user?.role === "admin" ? "/admin/dashboard" : studentComplaintPath);
      showAlert("Login successful. Redirecting...", "success");
      setTimeout(() => {
        window.location.href = destination;
      }, 800);
    } else {
      showAlert(result.error || "Login failed. Please check your email and password.", "danger");
    }
  });
}

if (document.getElementById("complaintForm")) {
  fetch("/me", { credentials: "same-origin" })
    .then((response) => {
      if (!response.ok) return null;
      return response.json();
    })
    .then((data) => {
      if (!data || !data.user) return;
      document.getElementById("complainantName").value = data.user.username || "";
      document.getElementById("contactEmail").value = data.user.email || "";
    });

  const updateComplaintPreview = () => {
    const title = document.getElementById("title").value;
    const description = document.getElementById("description").value;
    const category = classifyPreview(title, description);
    const priority = priorityPreview(category, title, description);
    document.getElementById("previewCategory").textContent = category;
    const priorityNode = document.getElementById("previewPriority");
    priorityNode.textContent = priority;
    priorityNode.className = `priority-dot priority-${priority}`;
    document.getElementById("previewTitle").textContent = title || "Start typing your complaint title.";
    document.getElementById("descriptionCount").textContent = description.length;
  };

  ["title", "description"].forEach((id) => {
    document.getElementById(id).addEventListener("input", updateComplaintPreview);
  });

  document.querySelectorAll("[data-keyword]").forEach((button) => {
    button.addEventListener("click", () => {
      const description = document.getElementById("description");
      description.value = `${description.value}${description.value ? " " : ""}${button.dataset.keyword}`;
      description.focus();
      updateComplaintPreview();
    });
  });

  document.getElementById("complaintForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const submitButton = document.querySelector("#complaintForm button[type='submit']");
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = "Submitting";
    }
    const formData = new FormData();
    formData.append("complainant_name", document.getElementById("complainantName").value);
    formData.append("contact_email", document.getElementById("contactEmail").value);
    formData.append("phone", document.getElementById("phone").value);
    formData.append("location", document.getElementById("location").value);
    formData.append("title", document.getElementById("title").value);
    formData.append("description", document.getElementById("description").value);
    const imageField = document.getElementById("image");
    if (imageField.files.length) {
      formData.append("image", imageField.files[0]);
    }
    const response = await fetch("/complaints", {
      method: "POST",
      headers: csrfHeaders(),
      body: formData,
      credentials: "same-origin",
    });
    const result = await response.json();
    if (submitButton) {
      submitButton.disabled = false;
      submitButton.textContent = "Submit Complaint";
    }
    if (response.ok) {
      showAlert("Complaint submitted successfully.", "success");
      document.getElementById("complaintForm").reset();
      const previewWrapper = document.getElementById("imagePreviewWrapper");
      const previewImage = document.getElementById("imagePreview");
      const previewName = document.getElementById("imagePreviewName");
      if (previewWrapper && previewImage && previewName) {
        previewWrapper.classList.add("d-none");
        previewImage.src = "";
        previewName.textContent = "";
      }
      updateComplaintPreview();
      if (document.getElementById("complaintTableBody")) {
        await loadStudentComplaints();
      }
    } else if (response.status === 401) {
      showAlert("Please login before registering a complaint.", "warning");
      setTimeout(() => {
        window.location.href = "/student/login";
      }, 800);
    } else {
      showAlert(result.error || "Complaint submission failed.", "danger");
    }
  });
}

const renderStatusBadge = (status) => {
  const statusMap = {
    pending: "warning",
    in_progress: "info",
    resolved: "success",
    closed: "secondary",
  };
  const badgeClass = statusMap[status] || "dark";
  return `<span class="badge bg-${badgeClass}">${status.replace(/_/g, " ")}</span>`;
};

const renderPriorityBadge = (priority) => {
  const priorityMap = {
    high: "danger",
    medium: "warning",
    low: "secondary",
  };
  const badgeClass = priorityMap[priority] || "dark";
  return `<span class="badge bg-${badgeClass}">${priority}</span>`;
};

const loadStudentComplaints = async () => {
  const response = await fetch("/complaints", { credentials: "same-origin" });
  if (!response.ok) {
    showAlert("Please login first.", "warning");
    return;
  }
  const data = await response.json();
  studentComplaints = data.complaints;
  renderStudentComplaints();
  const total = studentComplaints.length;
  const pending = studentComplaints.filter((c) => c.status === "pending").length;
  const inProgress = studentComplaints.filter((c) => c.status === "in_progress").length;
  const resolved = studentComplaints.filter((c) => c.status === "resolved").length;
  animateCount("totalCount", total);
  animateCount("pendingCount", pending);
  animateCount("inProgressCount", inProgress);
  animateCount("resolvedCount", resolved);
};

const animateCount = (id, target) => {
  const node = document.getElementById(id);
  if (!node) return;
  const start = Number(node.textContent) || 0;
  const duration = 450;
  const startTime = performance.now();
  const tick = (now) => {
    const progress = Math.min((now - startTime) / duration, 1);
    node.textContent = Math.round(start + (target - start) * progress);
    if (progress < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
};

const renderStudentComplaints = () => {
  const tableBody = document.getElementById("complaintTableBody");
  if (!tableBody) return;
  const search = document.getElementById("studentSearch")?.value.trim().toLowerCase() || "";
  const visible = studentComplaints.filter((complaint) => {
    const matchesSearch = [
    complaint.title,
    complaint.description,
    complaint.location,
    complaint.category,
    complaint.priority,
    complaint.status,
    ].join(" ").toLowerCase().includes(search);
    if (!matchesSearch) return false;
    if (activeFilter.type === "all") return true;
    return String(complaint[activeFilter.type] || "") === activeFilter.value;
  });
  const rows = visible.map((complaint) => `
    <tr>
      <td><div class="table-title">${escapeHtml(complaint.title)}</div></td>
      <td><div class="table-description" title="${escapeHtml(complaint.description || "")}">${escapeHtml(complaint.description || "")}</div></td>
      <td><div class="table-location">${escapeHtml(complaint.location || "")}</div></td>
      <td>${escapeHtml(complaint.category)}</td>
      <td>${renderPriorityBadge(complaint.priority)}</td>
      <td>${renderStatusBadge(complaint.status)}</td>
      <td>${complaint.image_url ? `<button type="button" class="image-thumb-link image-open-btn" data-image="${encodeURI(complaint.image_url)}"><img class="image-thumb" src="${encodeURI(complaint.image_url)}" alt="Complaint attachment"></button>` : "<span class=\"text-muted\">No image</span>"}</td>
      <td>${new Date(complaint.created_at).toLocaleString()}</td>
    </tr>
  `).join("");
  tableBody.innerHTML = rows || `<tr><td colspan="8"><div class="empty-state">No complaints match your search.</div></td></tr>`;
};

if (document.getElementById("complaintTableBody")) {
  loadStudentComplaints();
}

if (document.getElementById("studentSearch")) {
  document.getElementById("studentSearch").addEventListener("input", renderStudentComplaints);
}

if (document.getElementById("quickFilters")) {
  document.getElementById("quickFilters").addEventListener("click", (event) => {
    const button = event.target.closest(".quick-filter-btn");
    if (!button) return;
    activeFilter = { type: button.dataset.filterType, value: button.dataset.filterValue };
    document.querySelectorAll(".quick-filter-btn").forEach((item) => {
      item.classList.remove("active");
      if (item.dataset.filterValue === "all") {
        item.classList.remove("btn-primary");
        item.classList.add("btn-outline-primary");
      }
    });
    if (button.dataset.filterValue === "all") {
      button.classList.remove("btn-outline-primary");
      button.classList.add("btn-primary");
    }
    button.classList.add("active");
    renderStudentComplaints();
  });

  const imageField = document.getElementById("image");
  if (imageField) {
    imageField.addEventListener("change", () => {
      const previewWrapper = document.getElementById("imagePreviewWrapper");
      const previewImage = document.getElementById("imagePreview");
      const previewName = document.getElementById("imagePreviewName");
      if (!previewWrapper || !previewImage || !previewName) return;
      const file = imageField.files && imageField.files[0];
      if (!file) {
        previewWrapper.classList.add("d-none");
        previewImage.src = "";
        previewName.textContent = "";
        return;
      }
      previewName.textContent = file.name;
      if (!file.type.startsWith("image/")) {
        previewWrapper.classList.add("d-none");
        previewImage.src = "";
        return;
      }
      const objectUrl = URL.createObjectURL(file);
      previewImage.src = objectUrl;
      previewWrapper.classList.remove("d-none");
      previewImage.onload = () => URL.revokeObjectURL(objectUrl);
    });
  }
}

if (document.getElementById("complaintTableBody")) {
  document.getElementById("complaintTableBody").addEventListener("click", (event) => {
    const button = event.target.closest(".image-open-btn");
    if (!button) return;
    const lightbox = document.getElementById("imageLightboxModal");
    const lightboxImage = document.getElementById("lightboxImage");
    if (!lightbox || !lightboxImage) return;
    lightboxImage.src = button.dataset.image || "";
    const modal = bootstrap.Modal.getOrCreateInstance(lightbox);
    modal.show();
  });
}
