/* reldoc explainer: shared behaviour. Plain script (no modules) so pages work from file://. */
(function () {
  "use strict";

  var D = window.RELDOC || {};
  var G = window.GLOSSARY || [];
  var STATIC = /[?&]static\b/.test(location.search);
  var REDUCED = STATIC || (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  var REPO = "../../"; // docs/explainer -> repository root

  // Every page, in reading order. sections: [id, title] for search and the page outline.
  var PAGES = [
    { id: "index", file: "index.html", title: "Start here", group: "0 · Begin",
      sections: [["what", "What reldoc is"], ["map", "The project in one picture"], ["deliverables", "The assignment, deliverable by deliverable"], ["machine", "The official machine"], ["how", "How to read this guide"]] },
    { id: "goals", file: "goals.html", title: "Files by goal", group: "0 · Begin",
      sections: [["goal1", "Goal 1 — Dataset and design"], ["goal2", "Goal 2 — Implementation and ingestion"], ["goal3", "Goal 3 — Queries, updates and transactions"], ["goal4", "Goal 4 — Indexes, plans and performance"], ["shared", "Shared by every goal"]] },
    { id: "words", file: "words.html", title: "Words first", group: "0 · Begin",
      sections: [["db", "Databases"], ["two", "The two databases"], ["moving", "Moving data"], ["speed", "Speed"], ["code", "Code"]] },
    { id: "setup", file: "setup.html", title: "Install and first run", group: "0 · Begin",
      sections: [["need", "What you need"], ["steps", "Six commands"], ["screen", "What you will see"], ["check", "Check it worked"], ["trouble", "When it does not"]] },
    { id: "data", file: "data.html", title: "The dataset and the sample", group: "1 · The data",
      sections: [["sources", "The three sources"], ["sample", "The 100,000-rating sample"], ["locations", "Where the users live"], ["numbers", "The numbers of the sample"]] },
    { id: "models", file: "models.html", title: "The two models", group: "1 · The data",
      sections: [["er", "Entities and relationships"], ["mysql", "MySQL: 13 tables"], ["mongo", "MongoDB: 5 collections"], ["one", "One movie, one user, one rating"], ["totals", "Stored totals"], ["copies", "Copies and what guards them"], ["rules", "Value rules"]] },
    { id: "etl", file: "etl.html", title: "ETL: from CSV to Parquet", group: "2 · Getting the data in",
      sections: [["pipeline", "The whole pipeline"], ["extract", "Extract"], ["transformers", "The seven transformers"], ["gates", "Quality gates"], ["parquet", "Parquet, written once"], ["trace", "Follow the call"]] },
    { id: "loading", file: "loading.html", title: "Loading both databases", group: "2 · Getting the data in",
      sections: [["creation", "Creation and validation scripts"], ["levels", "Levels and batches"], ["timed", "What is timed"], ["ingestion", "Ingestion times"], ["forkjoin", "Parallel loads"], ["finish", "The finish step"], ["trace", "Follow the call"]] },
    { id: "verify", file: "verify.html", title: "Verify: the same data", group: "2 · Getting the data in",
      sections: [["evidence", "The evidence"], ["checks", "The 13 checks"], ["break", "Break the data"]] },
    { id: "queries", file: "queries.html", title: "Reads R1–R10", group: "3 · Using the data",
      sections: [["kinds", "Four kinds of question"], ["explorer", "Query explorer"], ["r6", "R6: the movie page"], ["spatial", "R9 and R10: near a point"], ["answers", "Same answers"]] },
    { id: "writes", file: "writes.html", title: "Writes and transactions", group: "3 · Using the data",
      sections: [["why", "Why a transaction"], ["w", "W1–W4 step by step"], ["errors", "Errors and retries"], ["rollback", "Rollback"]] },
    { id: "concurrency", file: "concurrency.html", title: "Many clients at once", group: "3 · Using the data",
      sections: [["block", "One block of clients"], ["mix", "What a client does"], ["conflict", "Wait or abort"], ["numbers", "Response times and conflicts"]] },
    { id: "indexes", file: "indexes.html", title: "Indexes and improvements", group: "4 · Making it fast",
      sections: [["what", "What an index is"], ["existing", "Indexes before tuning"], ["groups", "The six groups"], ["improvements", "The two improvements"], ["cost", "Cost on writes"]] },
    { id: "plans", file: "plans.html", title: "Query plans", group: "4 · Making it fast",
      sections: [["read", "How to read a plan"], ["before", "Plans before and after"], ["capture", "How we capture them"]] },
    { id: "method", file: "method.html", title: "How we measure", group: "4 · Making it fast",
      sections: [["timing", "The timing loop"], ["stats", "Median, p95 and the 10% rule"], ["states", "State benchmarks"], ["fair", "What keeps it fair"]] },
    { id: "results", file: "results.html", title: "Results and why", group: "4 · Making it fast",
      sections: [["times", "Times before and after"], ["throughput", "Throughput"], ["storage", "Storage"], ["robust", "Seeds, durability, cores"], ["verdict", "Which database for what"]] },
    { id: "commands", file: "commands.html", title: "Every command", group: "5 · Running it",
      sections: [["make", "make targets"], ["reldoc", "reldoc commands"], ["output", "What each one prints"]] },
    { id: "levels", file: "levels.html", title: "Levels, sessions and resume", group: "5 · Running it",
      sections: [["levels", "The six levels"], ["steps", "Every step and why"], ["sessions", "Sessions and resume"], ["status", "Watching a run"]] },
    { id: "reports", file: "reports.html", title: "Reports and the summary", group: "5 · Running it",
      sections: [["folder", "The data folder"], ["json", "One report, field by field"], ["summary", "The summary, section by section"], ["explainer", "This guide's numbers"]] },
    { id: "config", file: "config.html", title: "Configuration", group: "5 · Running it",
      sections: [["env", "The .env file"], ["settings", "Settings in the code"], ["compose", "Docker Compose"], ["seeds", "Seeds and versions"]] },
    { id: "code", file: "code.html", title: "How the code is organised", group: "6 · The code",
      sections: [["folders", "The folders"], ["layers", "Layers and import rules"], ["naming", "Naming rules"], ["extras", "Core and extras"]] },
    { id: "patterns", file: "patterns.html", title: "Patterns, with the call followed", group: "6 · The code",
      sections: [["interface", "Interface (I…)"], ["base", "Base class and template method"], ["dto", "DTOs and enums"], ["di", "Dependency injection"], ["dip", "Dependency inversion"], ["builder", "Builder"], ["with", "Context manager (with)"], ["command", "Command"], ["chain", "Chain of transformers"], ["settings", "Settings"]] },
    { id: "trace", file: "trace.html", title: "A command, start to end", group: "6 · The code",
      sections: [["rebuild", "make rebuild"], ["time", "make time"], ["level", "make level-0"]] },
    { id: "where", file: "where.html", title: "Where is…?", group: "6 · The code",
      sections: [["questions", "Where is it done?"], ["symptoms", "Something broke: where to look"]] },
    { id: "testing", file: "testing.html", title: "Tests and debugging", group: "6 · The code",
      sections: [["tests", "The tests"], ["run", "How to run them"], ["debug", "Debugging tools"]] },
    { id: "glossary", file: "glossary.html", title: "Glossary", group: "6 · The code", sections: [] }
  ];

  // --- small helpers ------------------------------------------------------------
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") node.textContent = attrs[k];
      else if (k === "html") node.innerHTML = attrs[k];
      else if (k.slice(0, 2) === "on") node.addEventListener(k.slice(2), attrs[k]);
      else node.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) { if (c != null) node.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return node;
  }
  function store(key, value) {
    try {
      if (value === undefined) return JSON.parse(localStorage.getItem("reldoc." + key));
      localStorage.setItem("reldoc." + key, JSON.stringify(value));
    } catch (e) { return null; }
    return value;
  }
  function fmt(n, digits) {
    if (n == null || isNaN(n)) return "–";
    var d = digits == null ? (Math.abs(n) >= 100 ? 0 : Math.abs(n) >= 10 ? 1 : 2) : digits;
    return Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function int(n) { return n == null ? "–" : Number(n).toLocaleString("en-US"); }
  function get(path) {
    return path.split(".").reduce(function (o, k) { return o == null ? undefined : o[k]; }, D);
  }
  // Code links open in the browser, PyCharm or VS Code (a per-viewer choice in the top bar).
  var OPENERS = ["browser", "pycharm", "vscode"];
  var OPENER_LABEL = { browser: "Browser", pycharm: "PyCharm", vscode: "VS Code" };
  function opener() { var o = store("open"); return OPENERS.indexOf(o) >= 0 ? o : "browser"; }
  function repoRoot() {
    var path = decodeURIComponent(location.pathname);
    var at = path.lastIndexOf("/docs/explainer/");
    return at < 0 ? null : path.slice(0, at + 1);
  }
  function hrefFor(file, line) {
    var mode = opener(), root = repoRoot();
    if (mode === "browser" || !root || location.protocol !== "file:") return REPO + file;
    var abs = root + file;
    if (mode === "vscode") return "vscode://file" + encodeURI(abs) + (line ? ":" + line : "");
    return "pycharm://open?file=" + encodeURIComponent(abs) + (line ? "&line=" + line : "");
  }
  function repoLink(file, line) {
    var a = el("a", { href: hrefFor(file, line), text: file + (line ? ":" + line : "") });
    a.setAttribute("data-repo", file);
    if (line) a.setAttribute("data-line", line);
    a.title = "Open " + file + (line ? " at line " + line : "") + " (" + OPENER_LABEL[opener()] + ")";
    return a;
  }
  function retarget() {
    $$("a[data-repo]").forEach(function (a) {
      var file = a.getAttribute("data-repo"), line = a.getAttribute("data-line");
      a.href = hrefFor(file, line);
      a.title = "Open " + file + (line ? " at line " + line : "") + " (" + OPENER_LABEL[opener()] + ")";
    });
  }
  function initOpener() {
    var theme = $("#theme-btn");
    if (!theme || location.protocol !== "file:") return;
    var btn = el("button", { class: "icon-btn", id: "open-btn", type: "button", title: "Where code links open: browser, PyCharm or VS Code" });
    function label() { btn.textContent = "Code: " + OPENER_LABEL[opener()]; }
    btn.addEventListener("click", function () {
      store("open", OPENERS[(OPENERS.indexOf(opener()) + 1) % OPENERS.length]);
      label();
      retarget();
    });
    label();
    theme.parentNode.insertBefore(btn, theme);
  }

  // --- theme ----------------------------------------------------------------------
  function applyTheme(mode) {
    var root = document.documentElement;
    if (mode === "light" || mode === "dark") root.setAttribute("data-theme", mode);
    else root.removeAttribute("data-theme");
    var btn = $("#theme-btn");
    if (btn) btn.textContent = mode === "dark" ? "Dark" : mode === "light" ? "Light" : "Auto";
  }
  function initTheme() {
    applyTheme(store("theme") || "auto");
    var btn = $("#theme-btn");
    if (!btn) return;
    btn.addEventListener("click", function () {
      var order = ["auto", "light", "dark"];
      var next = order[(order.indexOf(store("theme") || "auto") + 1) % 3];
      store("theme", next);
      applyTheme(next);
    });
  }

  // --- navigation -------------------------------------------------------------------
  var current = document.body.getAttribute("data-page");

  function initNav() {
    var nav = $("#nav");
    if (!nav) return;
    var seen = store("seen") || {};
    seen[current] = true;
    store("seen", seen);
    nav.innerHTML = "";
    var groups = {};
    PAGES.forEach(function (p) { (groups[p.group] = groups[p.group] || []).push(p); });
    Object.keys(groups).forEach(function (g) {
      nav.appendChild(el("h4", { text: g }));
      var ol = el("ol");
      groups[g].forEach(function (p) {
        var li = el("li", { class: seen[p.id] ? "seen" : "" });
        var a = el("a", { href: p.file }, [el("span", { class: "dot", "aria-hidden": "true" }), p.title]);
        if (p.id === current) a.setAttribute("aria-current", "page");
        li.appendChild(a);
        if (p.id === current) {
          var heads = $$("main h2[id]");
          if (heads.length) {
            var toc = el("ol", { class: "toc" });
            heads.forEach(function (h) {
              toc.appendChild(el("li", {}, [el("a", { href: "#" + h.id, "data-toc": h.id, text: h.textContent })]));
            });
            li.appendChild(toc);
          }
        }
        ol.appendChild(li);
      });
      nav.appendChild(ol);
    });
    var count = PAGES.filter(function (p) { return seen[p.id]; }).length;
    var prog = el("div", { class: "progress" }, [count + " of " + PAGES.length + " pages read", el("div", { class: "bar" }, [el("i")])]);
    nav.appendChild(prog);
    requestAnimationFrame(function () { $("i", prog).style.transform = "scaleX(" + (count / PAGES.length) + ")"; });

    var menu = $("#menu-btn");
    if (menu) menu.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      menu.setAttribute("aria-expanded", String(open));
    });
    nav.addEventListener("click", function (e) { if (e.target.closest("a")) nav.classList.remove("open"); });

    // highlight the section being read
    if ("IntersectionObserver" in window) {
      var obs = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (!en.isIntersecting) return;
          $$("[data-toc]").forEach(function (a) { a.classList.toggle("active", a.getAttribute("data-toc") === en.target.id); });
        });
      }, { rootMargin: "-20% 0px -70% 0px" });
      $$("main h2[id]").forEach(function (h) { obs.observe(h); });
    }
  }

  function initPager() {
    var pager = $("#pager");
    if (!pager) return;
    var i = PAGES.findIndex(function (p) { return p.id === current; });
    var prev = PAGES[i - 1], next = PAGES[i + 1];
    pager.appendChild(prev ? el("a", { href: prev.file, class: "prev" }, [el("small", { text: "← Previous" }), prev.title]) : el("span"));
    pager.appendChild(next ? el("a", { href: next.file, class: "next" }, [el("small", { text: "Next →" }), next.title]) : el("span"));
  }

  // --- search ---------------------------------------------------------------------------
  function searchIndex() {
    var items = [];
    PAGES.forEach(function (p) {
      items.push({ title: p.title, where: "Page", href: p.file, text: p.title });
      p.sections.forEach(function (s) { items.push({ title: s[1], where: p.title, href: p.file + "#" + s[0], text: s[1] }); });
    });
    G.forEach(function (t) { items.push({ title: t.term, where: "Glossary", href: "glossary.html#" + t.id, text: t.term + " " + t.def }); });
    return items;
  }
  function initSearch() {
    var box = $("#search");
    if (!box) return;
    var input = $("input", box), list = $(".results", box);
    var items = searchIndex(), shown = [], sel = -1;
    function render(q) {
      list.innerHTML = "";
      sel = -1;
      q = q.trim().toLowerCase();
      if (!q) { list.classList.remove("open"); return; }
      var words = q.split(/\s+/);
      shown = items.map(function (it) {
        var t = it.text.toLowerCase(), title = it.title.toLowerCase(), score = 0;
        for (var i = 0; i < words.length; i++) {
          if (t.indexOf(words[i]) < 0) return null;
          score += title.indexOf(words[i]) === 0 ? 3 : title.indexOf(words[i]) >= 0 ? 2 : 1;
        }
        return { it: it, score: score };
      }).filter(Boolean).sort(function (a, b) { return b.score - a.score; }).slice(0, 12).map(function (x) { return x.it; });
      if (!shown.length) list.appendChild(el("div", { class: "muted", style: "padding:8px 10px", text: "Nothing found." }));
      shown.forEach(function (it, i) {
        list.appendChild(el("a", { href: it.href, role: "option", id: "sr-" + i }, [it.title, el("small", { text: it.where })]));
      });
      list.classList.add("open");
    }
    input.addEventListener("input", function () { render(input.value); });
    input.addEventListener("keydown", function (e) {
      var links = $$("a", list);
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        sel = Math.max(0, Math.min(links.length - 1, sel + (e.key === "ArrowDown" ? 1 : -1)));
        links.forEach(function (a, i) { a.setAttribute("aria-selected", String(i === sel)); });
      } else if (e.key === "Enter" && links.length) {
        location.href = links[Math.max(sel, 0)].href;
      } else if (e.key === "Escape") { input.value = ""; render(""); input.blur(); }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "/" && document.activeElement !== input && !/input|textarea|select/i.test(document.activeElement.tagName)) {
        e.preventDefault(); input.focus();
      }
    });
    document.addEventListener("click", function (e) { if (!box.contains(e.target)) list.classList.remove("open"); });
  }

  // --- glossary terms in the text -------------------------------------------------------
  var pop;
  function initTerms() {
    var byId = {};
    G.forEach(function (t) { byId[t.id] = t; });
    $$("[data-term]").forEach(function (node) {
      var t = byId[node.getAttribute("data-term")];
      if (!t || node._term) return;
      node._term = true;
      node.classList.add("term");
      if (node.tagName !== "A") { node.setAttribute("tabindex", "0"); node.setAttribute("role", "button"); }
      node.setAttribute("aria-label", node.textContent + ": " + t.def);
      function show() {
        hide();
        pop = el("div", { class: "pop", role: "tooltip" }, [el("b", { text: t.term }), document.createElement("br"), t.def + " ",
          el("a", { href: "glossary.html#" + t.id, text: "Glossary →" })]);
        document.body.appendChild(pop);
        var r = node.getBoundingClientRect();
        pop.style.left = Math.max(8, Math.min(window.scrollX + r.left, window.scrollX + document.documentElement.clientWidth - pop.offsetWidth - 8)) + "px";
        pop.style.top = (window.scrollY + r.bottom + 6) + "px";
      }
      node.addEventListener("mouseenter", show);
      node.addEventListener("focus", show);
      node.addEventListener("mouseleave", function () { setTimeout(function () { if (pop && !pop.matches(":hover")) hide(); }, 200); });
      node.addEventListener("blur", function () { setTimeout(hide, 150); });
      node.addEventListener("keydown", function (e) { if (e.key === "Escape") hide(); });
    });
  }
  function hide() { if (pop) { pop.remove(); pop = null; } }

  // --- sources --------------------------------------------------------------------------
  // <p class="src" data-src="etl.source"></p> lists the manifests behind a widget;
  // <p class="src" data-files="src/a.py, src/b.py"></p> lists code files.
  function initSources(root) {
    $$("[data-src]", root).forEach(function (node) {
      if (node._src) return;
      node._src = true;
      var s = get(node.getAttribute("data-src"));
      var list = Array.isArray(s) ? s : s ? [s] : [];
      if (!list.length) { node.textContent = "no data yet: run a level, then scripts/docs/explainer_data.py"; return; }
      list.forEach(function (x, i) {
        if (i) node.appendChild(document.createTextNode(", "));
        node.appendChild(repoLink(x.file));
        if (x.session) node.appendChild(document.createTextNode(" (session " + x.session + ")"));
      });
    });
    $$("[data-files]", root).forEach(function (node) {
      if (node._src) return;
      node._src = true;
      node.getAttribute("data-files").split(",").map(function (f) { return f.trim(); }).forEach(function (f, i) {
        if (i) node.appendChild(document.createTextNode(", "));
        var m = f.match(/^(.*?)(?::(\d+))?$/);
        node.appendChild(repoLink(m[1], m[2]));
      });
    });
  }

  // --- components ------------------------------------------------------------------------
  function code(key, opts) {
    opts = opts || {};
    var c = typeof key !== "string" ? key : key.indexOf("code.") === 0 ? (D.code || {})[key.slice(5)] : get(key);
    var box = el("figure", { class: "code" });
    if (!c) { box.appendChild(el("pre", { text: "(excerpt not found: " + key + ")" })); return box; }
    var lines = c.text.split("\n"), first = c.line || 1;
    box.appendChild(el("header", {}, [el("span", { text: opts.title || "" }), repoLink(c.file, first)]));
    var pre = el("pre");
    lines.forEach(function (ln, i) {
      var hl = (opts.highlight && opts.highlight.test(ln)) || (opts.lines && opts.lines.indexOf(first + i) >= 0);
      var row = el("span", { class: "row" + (hl ? " hl" : "") });
      row.appendChild(el("span", { class: "ln", text: String(first + i) }));
      row.appendChild(document.createTextNode(ln));
      pre.appendChild(row);
    });
    box.appendChild(pre);
    return box;
  }

  function segmented(container, options, onChange, initial) {
    var seg = el("div", { class: "seg", role: "group" });
    options.forEach(function (o) {
      var b = el("button", { type: "button", "aria-pressed": "false", text: o.label });
      b.addEventListener("click", function () { pick(o.value); });
      b._value = o.value;
      seg.appendChild(b);
    });
    function pick(v) {
      $$("button", seg).forEach(function (b) { b.setAttribute("aria-pressed", String(b._value === v)); });
      onChange(v);
    }
    container.appendChild(seg);
    pick(initial == null ? options[0].value : initial);
    return { pick: pick };
  }

  // stepper(host, [{title, render(stage)}]): numbered steps with previous/next and the arrow keys.
  function stepper(host, steps, opts) {
    opts = opts || {};
    host.classList.add("stepper");
    var bar = el("div", { class: "steps", role: "tablist" });
    var stage = el("div", { class: "stage", "aria-live": "polite" });
    var ctrl = el("div", { class: "controls" });
    var prev = el("button", { class: "btn", type: "button", text: "← Previous" });
    var next = el("button", { class: "btn primary", type: "button", text: "Next →" });
    var all = el("button", { class: "btn", type: "button", text: "Show all" });
    ctrl.append(prev, next, all);
    host.append(bar, stage, ctrl);
    var i = 0;
    steps.forEach(function (s, k) {
      var b = el("button", { type: "button", role: "tab", text: (k + 1) + ". " + s.title });
      b.addEventListener("click", function () { go(k); });
      bar.appendChild(b);
    });
    function go(k) {
      i = Math.max(0, Math.min(steps.length - 1, k));
      $$("button", bar).forEach(function (b, n) {
        b.classList.toggle("done", n < i);
        if (n === i) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
      });
      stage.innerHTML = "";
      steps[i].render(stage, i);
      prev.disabled = i === 0;
      next.disabled = i === steps.length - 1;
      if (opts.onStep) opts.onStep(i);
    }
    prev.addEventListener("click", function () { go(i - 1); });
    next.addEventListener("click", function () { go(i + 1); });
    all.addEventListener("click", function () {
      stage.innerHTML = "";
      steps.forEach(function (s, k) { var part = el("div"); part.appendChild(el("h4", { text: (k + 1) + ". " + s.title })); s.render(part, k); stage.appendChild(part); });
    });
    host.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { go(i + 1); e.preventDefault(); }
      if (e.key === "ArrowLeft") { go(i - 1); e.preventDefault(); }
    });
    go(opts.start || 0);
    return { go: go };
  }

  // trace(host, steps): "follow the call", one step per line that runs.
  // step: { title, code: excerpt key ("etl.timed_load") or excerpt object, line: number or [numbers] to
  //         highlight, say: html (what happens), memory: [[name, value]] (what the variables hold now) }
  function trace(host, steps, opts) {
    opts = opts || {};
    host.classList.add("trace");
    return stepper(host, steps.map(function (s, k) {
      return { title: s.title, render: function (stage) {
        var grid = el("div", { class: "trace-grid" });
        var left = el("div", { class: "trace-code" });
        var c = typeof s.code === "string" ? (D.code || {})[s.code] : s.code;
        var lines = s.line == null ? [] : [].concat(s.line);
        if (c) left.appendChild(code(c, { title: s.file || (c.file + (lines.length ? ":" + lines[0] : "")), lines: lines, highlight: s.highlight }));
        else left.appendChild(el("p", { class: "muted", text: "(excerpt not found: " + s.code + ")" }));
        var right = el("div", { class: "trace-say" });
        right.appendChild(el("div", { class: "trace-step", text: "Step " + (k + 1) + " of " + steps.length }));
        right.appendChild(el("div", { html: s.say || "" }));
        if (s.memory && s.memory.length) {
          var mem = el("table", { class: "t mem" });
          mem.appendChild(el("thead", {}, [el("tr", {}, [el("th", { text: "In memory now" }), el("th", { text: "" })])]));
          var tb = el("tbody");
          s.memory.forEach(function (m) {
            tb.appendChild(el("tr", {}, [el("td", {}, [el("code", { text: m[0] })]), el("td", { html: m[1] })]));
          });
          mem.appendChild(tb);
          right.appendChild(mem);
        }
        if (s.next) right.appendChild(el("p", { class: "trace-next", html: "<b>Next:</b> " + s.next }));
        grid.append(left, right);
        stage.appendChild(grid);
        requestAnimationFrame(function () {
          var pre = left.querySelector("pre"), hl = pre && pre.querySelector(".row.hl");
          if (pre && hl) pre.scrollTop = Math.max(0, hl.offsetTop - pre.clientHeight / 3);
        });
      } };
    }), opts);
  }

  // table(rows, columns): columns [{label, key|value(row), num}]
  function table(rows, columns) {
    var t = el("table", { class: "t" });
    var thead = el("thead"), tr = el("tr");
    columns.forEach(function (c) { tr.appendChild(el("th", { class: c.num ? "n" : "", text: c.label })); });
    thead.appendChild(tr); t.appendChild(thead);
    var tb = el("tbody");
    rows.forEach(function (r) {
      var row = el("tr");
      columns.forEach(function (c) {
        var v = c.value ? c.value(r) : r[c.key];
        var td = el("td", { class: c.num ? "n" : "" });
        if (v instanceof Node) td.appendChild(v); else td.textContent = v == null ? "–" : v;
        row.appendChild(td);
      });
      tb.appendChild(row);
    });
    t.appendChild(tb);
    return el("div", { class: "scroll-x" }, [t]);
  }

  // bars(series, opts): grouped horizontal bars; series [{label, values:[{name, value, cls}]}]; opts {max, min, log, unit, digits}
  function bars(series, opts) {
    opts = opts || {};
    var max = opts.max || Math.max.apply(null, series.reduce(function (a, s) { return a.concat(s.values.map(function (v) { return v.value || 0; })); }, [1]));
    var log = !!opts.log, minv = opts.min || 0.1;
    function scale(v) {
      if (!v) return 0;
      if (log) return Math.max(0, (Math.log10(v) - Math.log10(minv)) / (Math.log10(max) - Math.log10(minv)));
      return v / max;
    }
    var wrap = el("div", { class: "bars" });
    series.forEach(function (s) {
      var row = el("div", { style: "display:grid;grid-template-columns:minmax(80px,140px) 1fr;gap:8px;align-items:center;margin:6px 0" });
      row.appendChild(el("div", { style: "font-size:var(--fs-sm);color:var(--ink)", text: s.label }));
      var col = el("div");
      s.values.forEach(function (v) {
        var line = el("div", { style: "display:flex;align-items:center;gap:6px;margin:2px 0" });
        var bar = el("div", { style: "height:14px;border-radius:4px;background:var(--" + (v.cls || "accent") + ");width:0", title: v.name + ": " + fmt(v.value, opts.digits) + (opts.unit || "") });
        line.appendChild(bar);
        line.appendChild(el("span", { style: "font-size:var(--fs-xs);color:var(--muted);white-space:nowrap", text: fmt(v.value, opts.digits) + (opts.unit || "") }));
        col.appendChild(line);
        var w = (100 * scale(v.value)) + "%";
        bar.style.width = w;
        if (!REDUCED) { bar.style.transformOrigin = "left"; bar.style.transform = "scaleX(0)"; requestAnimationFrame(function () { bar.style.transition = "transform 0.6s"; bar.style.transform = "none"; }); }
      });
      row.appendChild(col);
      wrap.appendChild(row);
    });
    return wrap;
  }

  // diagram(svgMarkup): inserts an SVG and wires boxes with data-key to a details panel.
  function clickable(svgHost, panel, details) {
    var boxes = $$("[data-key]", svgHost);
    function pick(key) {
      boxes.forEach(function (b) { b.classList.toggle("sel", b.getAttribute("data-key") === key); });
      panel.innerHTML = "";
      var d = details[key];
      if (d) d(panel);
    }
    boxes.forEach(function (b) {
      b.classList.add("click");
      b.setAttribute("tabindex", "0");
      b.setAttribute("role", "button");
      b.addEventListener("click", function () { pick(b.getAttribute("data-key")); });
      b.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(b.getAttribute("data-key")); } });
    });
    return { pick: pick };
  }

  window.UI = {
    D: D, G: G, STATIC: STATIC, REDUCED: REDUCED, REPO: REPO, PAGES: PAGES,
    $: $, $$: $$, el: el, fmt: fmt, int: int, get: get, repoLink: repoLink, hrefFor: hrefFor,
    code: code, sources: initSources, segmented: segmented, stepper: stepper, trace: trace, table: table, bars: bars, clickable: clickable, store: store
  };

  function boot() {
    if (STATIC) document.documentElement.classList.add("static");
    initTheme();
    initOpener();
    initNav();
    initPager();
    initSearch();
    initSources();
    initTerms();
    if (typeof window.page === "function") window.page(window.UI);
    initSources(); // sources and terms added by the page's own widgets
    initTerms();
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") hide(); });
    // widgets that redraw (tabs, steppers) add new sources and terms later
    var main = $("main"), queued = false;
    if (main && "MutationObserver" in window) new MutationObserver(function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () { queued = false; initSources(main); initTerms(); });
    }).observe(main, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
