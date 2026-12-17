(function () {
  "use strict";

  // 1. Mobile navigation toggle
  const toggleBtn = document.getElementById("mobile-nav-toggle");
  const mobileNav = document.getElementById("mobile-nav-drawer");
  if (toggleBtn && mobileNav) {
    toggleBtn.addEventListener("click", () => {
      const isOpen = mobileNav.classList.toggle("open");
      toggleBtn.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // 2. First-party anonymous live visitor heartbeat (45s interval)
  const csrfToken =
    document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";

  const sendHeartbeat = () => {
    if (document.visibilityState === "hidden") return;
    fetch("/api/analytics/heartbeat", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({ path: window.location.pathname }),
    }).catch(() => {});
  };

  window.setInterval(sendHeartbeat, 45000);
})();
