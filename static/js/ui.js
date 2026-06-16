const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const applyTheme = (theme) => {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("adminTheme", theme);
  const toggle = document.getElementById("themeToggle");
  if (toggle) {
    toggle.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
  }
};

const savedTheme = localStorage.getItem("adminTheme") || "light";
applyTheme(savedTheme);

const themeToggle = document.getElementById("themeToggle");
if (themeToggle) {
  themeToggle.addEventListener("click", () => {
    const nextTheme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(nextTheme);
  });
}

const greetingNode = document.querySelector("[data-live-greeting]");
if (greetingNode) {
  const hour = new Date().getHours();
  const dayPart = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  greetingNode.textContent = `${dayPart}, tell us what went wrong`;
}

const currentPath = window.location.pathname;
document.querySelectorAll(".navbar .nav-link").forEach((link) => {
  if (link.getAttribute("href") === currentPath) {
    link.classList.add("active");
  }
});

const progressBar = document.getElementById("scrollProgress");
const updateScrollProgress = () => {
  if (!progressBar) return;
  const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
  const progress = maxScroll > 0 ? (window.scrollY / maxScroll) * 100 : 0;
  progressBar.style.width = `${Math.min(100, Math.max(0, progress))}%`;
};
updateScrollProgress();
window.addEventListener("scroll", updateScrollProgress, { passive: true });
window.addEventListener("resize", updateScrollProgress);

if (!prefersReducedMotion) {
  let rafId = null;
  window.addEventListener("pointermove", (event) => {
    if (rafId) return;
    rafId = requestAnimationFrame(() => {
      document.documentElement.style.setProperty("--mx", `${event.clientX}px`);
      document.documentElement.style.setProperty("--my", `${event.clientY}px`);
      rafId = null;
    });
  }, { passive: true });

  const revealTargets = document.querySelectorAll(".app-card, .page-header, .student-pulse, .command-ribbon, .status-strip");
  const revealObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-visible");
      revealObserver.unobserve(entry.target);
    });
  }, { threshold: 0.12 });

  revealTargets.forEach((target) => {
    target.classList.add("reveal-ready");
    revealObserver.observe(target);
  });

  if (window.innerWidth > 991) {
    const tiltTargets = document.querySelectorAll(".metric-card, .insight-card, .submit-card, .preview-card, .auth-card");
    tiltTargets.forEach((card) => {
      card.addEventListener("pointermove", (event) => {
        const rect = card.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width;
        const y = (event.clientY - rect.top) / rect.height;
        const rotateX = (0.5 - y) * 6;
        const rotateY = (x - 0.5) * 6;
        card.style.transform = `perspective(900px) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg)`;
      });
      card.addEventListener("pointerleave", () => {
        card.style.transform = "";
      });
    });
  }
}

document.querySelectorAll(".btn").forEach((button) => {
  button.addEventListener("click", (event) => {
    const wave = document.createElement("span");
    wave.className = "btn-ripple-wave";
    const rect = button.getBoundingClientRect();
    wave.style.left = `${event.clientX - rect.left}px`;
    wave.style.top = `${event.clientY - rect.top}px`;
    button.appendChild(wave);
    setTimeout(() => wave.remove(), 600);
  });
});
