/* ChakraView — Dashboard UI & Sidebar Interactions */
document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("sidebar");
  const toggleBtn = document.getElementById("menuToggle");
  const backdrop = document.getElementById("sidebarBackdrop");

  function closeSidebar() {
    sidebar?.classList.remove("open");
    backdrop?.classList.remove("open");
  }

  toggleBtn?.addEventListener("click", () => {
    sidebar?.classList.toggle("open");
    backdrop?.classList.toggle("open");
  });

  backdrop?.addEventListener("click", closeSidebar);

  // Sync button loading state feedback
  document.querySelectorAll("form.sync-form").forEach((form) => {
    form.addEventListener("submit", () => {
      const btn = form.querySelector("button[type='submit']");
      if (btn) {
        btn.disabled = true;
        btn.dataset.originalText = btn.textContent;
        btn.textContent = "Syncing real data...";
      }
    });
  });

  // Live UTC clock in top navbar
  const clockEl = document.getElementById("utcClock");
  if (clockEl) {
    const updateClock = () => {
      const now = new Date();
      clockEl.textContent = now.toISOString().slice(11, 19) + " UTC";
    };
    updateClock();
    setInterval(updateClock, 1000);
  }
});
