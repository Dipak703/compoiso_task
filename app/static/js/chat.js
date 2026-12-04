(function () {
  const panel = document.querySelector("[data-chat]");
  if (!panel) {
    return;
  }

  const slug = panel.getAttribute("data-slug");
  const log = panel.querySelector("[data-chat-log]");
  const form = panel.querySelector("[data-chat-form]");
  const input = form.querySelector("textarea");
  const sendButton = form.querySelector("button[type=submit]");
  const history = [];
  const urlPattern = /https?:\/\/[^\s<>"')\]]+/g;
  let busy = false;

  const fab = document.querySelector("[data-chat-fab]");

  function open() {
    panel.hidden = false;
    if (fab) {
      fab.hidden = true;
    }
    input.focus();
  }

  function close() {
    panel.hidden = true;
    if (fab) {
      fab.hidden = false;
    }
  }

  document.querySelectorAll("[data-chat-open]").forEach(function (button) {
    button.addEventListener("click", open);
  });
  panel.querySelector("[data-chat-close]").addEventListener("click", close);
  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "i") {
      event.preventDefault();
      if (panel.hidden) {
        open();
      } else {
        close();
      }
    }
    if (event.key === "Escape" && !panel.hidden) {
      close();
    }
  });

  function addMessage(role, text) {
    const bubble = document.createElement("div");
    bubble.className = "chat-msg " + role;
    bubble.textContent = text;
    log.appendChild(bubble);
    log.scrollTop = log.scrollHeight;
    return bubble;
  }

  // Rebuild the finished answer with real links; text stays text, so nothing from the model becomes HTML
  function linkify(bubble) {
    const text = bubble.textContent;
    bubble.textContent = "";
    let last = 0;
    text.replace(urlPattern, function (match, offset) {
      const url = match.replace(/[.,;:]+$/, "");
      bubble.appendChild(document.createTextNode(text.slice(last, offset)));
      const link = document.createElement("a");
      link.href = url;
      link.textContent = url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      bubble.appendChild(link);
      last = offset + url.length;
      return match;
    });
    bubble.appendChild(document.createTextNode(text.slice(last)));
  }

  async function ask(question) {
    if (busy || !question.trim()) {
      return;
    }
    busy = true;
    sendButton.disabled = true;
    const suggestions = panel.querySelector(".chat-suggest");
    if (suggestions) {
      suggestions.remove();
    }

    addMessage("user", question);
    history.push({ role: "user", content: question });
    const bubble = addMessage("bot", "");
    const spinner = document.createElement("span");
    spinner.className = "spinner";
    bubble.appendChild(spinner);
    let answer = "";

    try {
      const response = await fetch("/chat/api_ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ slug: slug, messages: history.slice(-10) }),
      });
      if (!response.ok) {
        const body = await response.json().catch(function () {
          return {};
        });
        const detail = body.errors && body.errors.length ? ": " + body.errors[0].message : "";
        throw new Error((body.message || "The assistant is unavailable") + detail);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) {
          break;
        }
        buffer += decoder.decode(chunk.value, { stream: true });
        const frames = buffer.split("\n\n");
        buffer = frames.pop();
        frames.forEach(function (frame) {
          if (!frame.startsWith("data: ")) {
            return;
          }
          const event = JSON.parse(frame.slice(6));
          if (event.type === "delta") {
            answer += event.text;
            bubble.textContent = answer;
            log.scrollTop = log.scrollHeight;
          }
          if (event.type === "error") {
            throw new Error(event.message);
          }
        });
      }
      if (!answer) {
        throw new Error("The assistant returned an empty answer. Try rephrasing.");
      }
      linkify(bubble);
      history.push({ role: "assistant", content: answer });
    } catch (error) {
      history.pop();
      bubble.classList.add("error");
      bubble.textContent = error.message || "Something went wrong. Try again.";
    } finally {
      busy = false;
      sendButton.disabled = false;
      log.scrollTop = log.scrollHeight;
    }
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    const question = input.value;
    input.value = "";
    ask(question);
  });

  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  panel.querySelectorAll("[data-chat-suggest]").forEach(function (button) {
    button.addEventListener("click", function () {
      ask(button.textContent);
    });
  });
})();
