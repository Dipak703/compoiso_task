(function () {
  const filter = document.getElementById("library-filter");

  function applyFilter() {
    const term = filter.value.trim().toLowerCase();
    document.querySelectorAll(".side-link").forEach(function (link) {
      const name = link.getAttribute("data-name") || "";
      link.style.display = name.includes(term) ? "" : "none";
    });
  }

  if (filter) {
    filter.addEventListener("input", applyFilter);
    filter.addEventListener("keydown", function (event) {
      if (event.key === "Enter") {
        const first = Array.from(document.querySelectorAll(".side-link")).find(function (link) {
          return link.style.display !== "none";
        });
        if (first) {
          window.location.href = first.href;
        }
      }
    });
  }

  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k" && filter) {
      event.preventDefault();
      filter.focus();
    }
  });

  function showError(message) {
    const target = document.querySelector("[data-form-error]");
    if (target) {
      target.textContent = message;
    }
  }

  async function startGeneration(payload, button) {
    showError("");
    const original = button.textContent;
    button.disabled = true;
    button.textContent = "Starting…";
    try {
      const response = await fetch("/generate/api_start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await response.json().catch(function () {
        return {};
      });
      if (!response.ok) {
        const detail = body.errors && body.errors.length ? body.errors[0].message : "";
        showError(body.message ? body.message + (detail ? ": " + detail : "") : "Could not start the agent.");
        return;
      }
      window.location.href = body.data.url;
    } catch (error) {
      showError("Network error. Check your connection and try again.");
    } finally {
      button.disabled = false;
      button.textContent = original;
    }
  }

  const form = document.querySelector("[data-generate-form]");
  if (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      const data = new FormData(form);
      const payload = { query: String(data.get("query") || "").trim() };
      if (data.get("provider")) {
        payload.provider = data.get("provider");
      }
      startGeneration(payload, form.querySelector("button[type=submit]"));
    });
  }

  document.querySelectorAll("[data-copy-text]").forEach(function (button) {
    button.addEventListener("click", async function () {
      try {
        await navigator.clipboard.writeText(button.getAttribute("data-copy-text"));
        button.textContent = "Copied";
      } catch (error) {
        button.textContent = "Copy failed";
      }
      setTimeout(function () {
        button.textContent = "Copy";
      }, 1600);
    });
  });

  const copyLink = document.querySelector("[data-copy-link]");
  if (copyLink) {
    copyLink.addEventListener("click", async function () {
      try {
        await navigator.clipboard.writeText(window.location.href.split("#")[0]);
        copyLink.textContent = "Link copied";
      } catch (error) {
        copyLink.textContent = "Copy failed";
      }
      setTimeout(function () {
        copyLink.textContent = "Copy link";
      }, 1800);
    });
  }
})();
