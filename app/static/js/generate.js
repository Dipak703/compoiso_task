(function () {
  const feed = document.querySelector("[data-feed]");
  if (!feed) {
    return;
  }

  const runId = feed.getAttribute("data-run-id");
  const empty = document.querySelector("[data-feed-empty]");
  const result = document.querySelector("[data-result]");
  const stats = { search: 0, fetch: 0, checks: 0 };
  const started = Date.now();
  let finished = false;

  const timer = setInterval(function () {
    document.querySelector('[data-stat="elapsed"]').textContent = Math.round((Date.now() - started) / 1000) + "s";
  }, 1000);

  function setStat(name, value) {
    document.querySelector('[data-stat="' + name + '"]').textContent = String(value);
  }

  function badge(text, tone) {
    const span = document.createElement("span");
    span.className = "badge" + (tone ? " badge-" + tone : "");
    span.textContent = text;
    return span;
  }

  function describe(event) {
    if (event.type === "search") {
      return { kind: badge("Search", "blue"), text: event.query };
    }
    if (event.type === "fetch") {
      const status = event.ok ? "read" : "failed" + (event.status ? " (" + event.status + ")" : "");
      return { kind: badge("Read", event.ok ? null : "red"), text: event.url, sub: (event.title ? event.title + " · " : "") + status };
    }
    if (event.type === "check") {
      return { kind: badge(event.passed ? "Pass" : "Fail", event.passed ? "pass" : "fail"), text: event.name + ": " + event.summary, sub: event.check_id + " · " + event.target };
    }
    if (event.type === "note") {
      return { kind: badge("Note"), text: event.message };
    }
    if (event.type === "error") {
      return { kind: badge("Error", "red"), text: event.message };
    }
    return { kind: badge(event.type === "done" ? "Done" : "Status", event.type === "done" ? "teal" : null), text: event.message || "Guide saved" };
  }

  function addRow(event) {
    if (empty) {
      empty.remove();
    }
    const parts = describe(event);
    const row = document.createElement("div");
    row.className = "feed-row";

    const time = document.createElement("span");
    time.className = "feed-time";
    time.textContent = (event.at || 0).toFixed(1) + "s";

    const kind = document.createElement("span");
    kind.className = "feed-kind";
    kind.appendChild(parts.kind);

    const text = document.createElement("span");
    text.className = "feed-text";
    text.textContent = parts.text || "";
    if (parts.sub) {
      const sub = document.createElement("div");
      sub.className = "sub";
      sub.textContent = parts.sub;
      text.appendChild(sub);
    }

    row.append(time, kind, text);
    feed.appendChild(row);
  }

  function showResult(html) {
    result.hidden = false;
    result.innerHTML = html;
  }

  function finish(event, source) {
    finished = true;
    clearInterval(timer);
    source.close();
    if (event.type === "done") {
      showResult('<a class="card"><span class="arrow">↗</span><div class="card-title"><h3>Guide ready</h3><span class="badge badge-teal">Saved</span></div><p>Opening it now…</p></a>');
      const target = "/guides/" + encodeURIComponent(event.slug);
      result.querySelector("a.card").setAttribute("href", target);
      setTimeout(function () {
        window.location.href = target;
      }, 1500);
    } else {
      showResult('<div class="card error"><div class="card-title"><h3>The agent couldn\'t finish</h3><span class="badge badge-red">Error</span></div><p></p><div class="btn-row" style="margin-top:14px"><a class="btn btn-sm" href="/#generate">Try again</a><a class="btn btn-sm" href="/">Browse the library</a></div></div>');
      result.querySelector("p").textContent = event.message || "Unknown error";
    }
  }

  const connection = document.querySelector("[data-conn]");
  // EventSource reconnects by itself and sends the last event ID, so the server resumes without repeats
  const source = new EventSource("/generate/" + runId + "/events");
  source.onopen = function () {
    connection.textContent = "";
  };
  source.onmessage = function (message) {
    const event = JSON.parse(message.data);
    if (event.type === "search") {
      stats.search += 1;
      setStat("search", stats.search);
    }
    if (event.type === "fetch" && event.ok) {
      stats.fetch += 1;
      setStat("fetch", stats.fetch);
    }
    if (event.type === "check" && event.passed) {
      stats.checks += 1;
      setStat("checks", stats.checks);
    }
    addRow(event);
    if (event.type === "done" || event.type === "error") {
      finish(event, source);
    }
  };
  source.onerror = function () {
    if (finished) {
      return;
    }
    if (source.readyState !== EventSource.CLOSED) {
      connection.textContent = "Reconnecting…";
      return;
    }
    clearInterval(timer);
    showResult('<div class="card error"><div class="card-title"><h3>Lost connection to the run</h3><span class="badge badge-amber">Disconnected</span></div><p>The guide may still finish. Reload this page to reconnect.</p></div>');
  };
})();
