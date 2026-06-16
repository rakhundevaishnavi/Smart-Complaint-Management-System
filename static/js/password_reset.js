const showPasswordResetAlert = (message, type = "success") => {
  const placeholder = document.getElementById("alertPlaceholder") || document.getElementById("flashMessages");
  if (!placeholder) return;
  placeholder.innerHTML = `<div class="alert alert-${type} alert-dismissible fade show" role="alert">${message}<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button></div>`;
};

const csrfToken = () => document.querySelector("meta[name='csrf-token']")?.content || "";
const csrfHeaders = (headers = {}) => ({ ...headers, "X-CSRFToken": csrfToken() });

if (document.getElementById("forgotPasswordForm")) {
  document.getElementById("forgotPasswordForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const response = await fetch("/forgot-password", {
      method: "POST",
      headers: csrfHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
      }),
      credentials: "same-origin",
    });
    const result = await response.json();
    if (response.ok) {
      showPasswordResetAlert("New password saved. Redirecting...", "success");
      setTimeout(() => {
        window.location.href = "/admin/login";
      }, 800);
    } else {
      showPasswordResetAlert(result.error || "Could not save new password.", "danger");
    }
  });
}

if (document.getElementById("resetPasswordForm")) {
  document.getElementById("resetPasswordForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = document.getElementById("resetPasswordForm");
    const response = await fetch("/reset-password", {
      method: "POST",
      headers: csrfHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        token: form.dataset.token,
        password: document.getElementById("password").value,
      }),
      credentials: "same-origin",
    });
    const result = await response.json();
    if (response.ok) {
      showPasswordResetAlert("Password reset successful. Redirecting...", "success");
      setTimeout(() => {
        window.location.href = "/admin/login";
      }, 800);
    } else {
      showPasswordResetAlert(result.error || "Password reset failed.", "danger");
    }
  });
}
