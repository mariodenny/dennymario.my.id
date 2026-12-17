(function () {
  "use strict";

  const csrfToken =
    document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";

  // 1. Mobile sidebar toggle
  const menuBtn = document.getElementById("admin-drawer-toggle");
  const sidebar = document.getElementById("admin-sidebar");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
    });
    document.addEventListener("click", (event) => {
      if (
        sidebar.classList.contains("open") &&
        !sidebar.contains(event.target) &&
        !menuBtn.contains(event.target)
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  // 2. Confirm dialogs for destructive actions
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const msg = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(msg)) {
        event.preventDefault();
      }
    });
  });

  // 3. Auto-slug generation (when slug input has not been manually edited)
  const titleInput = document.querySelector("[data-slug-source]");
  const slugInput = document.querySelector("[data-slug-target]");
  if (titleInput && slugInput) {
    let manualEdit = slugInput.value.trim().length > 0;
    slugInput.addEventListener("input", () => {
      manualEdit = slugInput.value.trim().length > 0;
    });
    titleInput.addEventListener("input", () => {
      if (manualEdit) return;
      const generated = titleInput.value
        .toLowerCase()
        .trim()
        .replace(/[^a-z0-9\s-]/g, "")
        .replace(/[\s_-]+/g, "-")
        .replace(/^-+|-+$/g, "");
      slugInput.value = generated;
    });
  }

  // 4. Local image upload preview
  document.querySelectorAll("input[type='file'][data-preview-target]").forEach((input) => {
    input.addEventListener("change", () => {
      const targetId = input.getAttribute("data-preview-target");
      const previewImg = document.getElementById(targetId);
      const file = input.files && input.files[0];
      if (!previewImg || !file) return;
      const reader = new FileReader();
      reader.onload = (e) => {
        previewImg.src = e.target.result;
        previewImg.closest(".img-preview-box")?.removeAttribute("hidden");
      };
      reader.readAsDataURL(file);
    });
  });

  // 5. Copy to clipboard buttons
  document.querySelectorAll("[data-copy-text]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const text = btn.getAttribute("data-copy-text") || "";
      try {
        await navigator.clipboard.writeText(text);
        const original = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(() => {
          btn.textContent = original;
        }, 1500);
      } catch (_err) {
        window.prompt("Copy URL:", text);
      }
    });
  });

  // 6. Lightweight editorial rich-text editor
  const richSurface = document.getElementById("rich-editor-surface");
  const hiddenTextarea = document.getElementById("rich-editor-input");
  const toolbar = document.getElementById("editor-toolbar");

  if (richSurface && hiddenTextarea && toolbar) {
    richSurface.innerHTML = hiddenTextarea.value || "<p></p>";

    const syncContent = () => {
      hiddenTextarea.value = richSurface.innerHTML;
    };

    richSurface.addEventListener("input", syncContent);
    const parentForm = richSurface.closest("form");
    if (parentForm) {
      parentForm.addEventListener("submit", syncContent);
    }

    toolbar.addEventListener("click", (event) => {
      const btn = event.target.closest("button[data-cmd]");
      if (!btn) return;
      event.preventDefault();
      richSurface.focus();

      const cmd = btn.getAttribute("data-cmd");
      const val = btn.getAttribute("data-val") || null;

      if (cmd === "formatBlock") {
        document.execCommand("formatBlock", false, val);
      } else if (cmd === "codeBlock") {
        const selection = window.getSelection()?.toString() || "code here";
        document.execCommand("insertHTML", false, `<pre><code>${selection.replace(/</g, "&lt;")}</code></pre><p></p>`);
      } else if (cmd === "createLink") {
        const url = window.prompt("Enter link URL (https://...):");
        if (url && /^https?:\/\//i.test(url.trim())) {
          document.execCommand("createLink", false, url.trim());
        }
      } else if (cmd === "insertImage") {
        const filePicker = document.getElementById("editor-inline-image-input");
        if (filePicker) filePicker.click();
      } else {
        document.execCommand(cmd, false, val);
      }
      syncContent();
    });

    const filePicker = document.getElementById("editor-inline-image-input");
    if (filePicker) {
      filePicker.addEventListener("change", async () => {
        const file = filePicker.files && filePicker.files[0];
        if (!file) return;
        const formData = new FormData();
        formData.append("image", file);
        formData.append("folder", filePicker.getAttribute("data-folder") || "blog");
        try {
          const resp = await fetch("/admin/media/upload-json", {
            method: "POST",
            headers: { "X-CSRFToken": csrfToken },
            body: formData,
          });
          const data = await resp.json();
          if (!resp.ok) {
            window.alert(data.error || "Image upload failed.");
            return;
          }
          richSurface.focus();
          document.execCommand(
            "insertHTML",
            false,
            `<figure><img src="${data.url}" alt="${(data.alt_text || "").replace(/"/g, "&quot;")}"></figure><p></p>`
          );
          syncContent();
        } catch (_err) {
          window.alert("Network error while uploading image.");
        } finally {
          filePicker.value = "";
        }
      });
    }
  }

  // 7. Live Visitors auto-refresh
  const liveContainer = document.getElementById("live-visitors-root");
  if (liveContainer) {
    const endpoint = liveContainer.getAttribute("data-endpoint");
    const countEl = document.getElementById("live-active-count");
    const updatedEl = document.getElementById("live-updated-at");
    const tbody = document.getElementById("live-visitors-tbody");

    const escapeHtml = (str) =>
      String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");

    const refreshLive = async () => {
      try {
        const resp = await fetch(endpoint, { headers: { Accept: "application/json" } });
        if (!resp.ok) return;
        const data = await resp.json();
        if (countEl) countEl.textContent = data.active_count;
        if (updatedEl) updatedEl.textContent = data.updated_at_wib;
        if (tbody) {
          if (!data.visitors || data.visitors.length === 0) {
            tbody.innerHTML =
              '<tr><td colspan="5" style="text-align:center;color:#5E5E5E;padding:24px;">No active visitors in the last 5 minutes.</td></tr>';
          } else {
            tbody.innerHTML = data.visitors
              .map(
                (v) => `<tr>
                  <td class="mono">${escapeHtml(v.anonymous_id)}</td>
                  <td class="mono">${escapeHtml(v.current_path)}</td>
                  <td>${escapeHtml(v.device_type)} / ${escapeHtml(v.browser)}</td>
                  <td>${escapeHtml(v.country)}</td>
                  <td class="mono">${escapeHtml(v.last_seen_wib)}</td>
                </tr>`
              )
              .join("");
          }
        }
      } catch (_err) {
        // Silent retry on next interval
      }
    };

    window.setInterval(refreshLive, 15000);
  }
})();
