const logoutForm = document.getElementById("logoutForm");
const logoutCsrfToken = () => document.querySelector("meta[name='csrf-token']")?.content || "";

if (logoutForm) {
  logoutForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = logoutForm.querySelector("button");
    if (button) {
      button.disabled = true;
      button.textContent = "Logging out";
    }

    await fetch("/logout", {
      method: "POST",
      headers: { "X-CSRFToken": logoutCsrfToken() },
      credentials: "same-origin",
    });
    window.location.href = "/admin/login";
  });
}
