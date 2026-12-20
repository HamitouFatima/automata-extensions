"""HTML template of the automaton simulator (see ``SimulationMixin.animate``).

One self-contained page: no external script, font or stylesheet. The
placeholders ``__TITLE__``, ``__WORD__``, ``__SVG__`` and ``__DATA__`` are
replaced by Python. The JavaScript re-implements the simulation (epsilon
closure + moves) on the data of the automaton, so the user can try any word
without Python.
"""

PAGE_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root {
    --bg: #f5f6f8; --card: #ffffff; --text: #1d2330; --muted: #5d6677; --border: #d5d9e2;
    --accent: #2457c5; --accent-text: #ffffff;
    --current: #ffd54f; --visited: #cfe3ff; --used: #e65100; --ok: #2e7d32; --ko: #c62828;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #14171f; --card: #1d222d; --text: #e8ebf2; --muted: #a3acbd; --border: #333a4a;
      --accent: #7aa2ff; --accent-text: #0e1320; --ok: #7bd88f; --ko: #ff8a80; --used: #ff9e57;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, "Segoe UI", Helvetica, Arial, sans-serif;
         background: var(--bg); color: var(--text); line-height: 1.45; }
  header { padding: 18px 24px 4px; }
  h1 { font-size: 1.35rem; margin: 0; }
  .sub { color: var(--muted); font-size: .9rem; margin-top: 2px; }
  main { display: grid; grid-template-columns: minmax(0, 3fr) minmax(300px, 2fr); gap: 16px;
         padding: 14px 24px 28px; }
  @media (max-width: 860px) { main { grid-template-columns: 1fr; padding: 12px 16px 24px; } }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; }
  .card h2 { font-size: .95rem; margin: 0 0 10px; color: var(--muted); font-weight: 600;
             text-transform: uppercase; letter-spacing: .04em; }
  #drawing { background: #ffffff; border-radius: 8px; overflow: auto; text-align: center; padding: 6px; }
  #drawing svg { max-width: 100%; height: auto; }
  #drawing svg g.node ellipse, #drawing svg g.node circle { transition: fill .25s; }
  #drawing svg g.node.visited ellipse:first-of-type,
  #drawing svg g.node.visited circle:first-of-type { fill: var(--visited); }
  #drawing svg g.node.current ellipse:first-of-type,
  #drawing svg g.node.current circle:first-of-type { fill: var(--current); stroke-width: 3; }
  #drawing svg g.node.accept ellipse:first-of-type,
  #drawing svg g.node.accept circle:first-of-type { fill: #a5d6a7; stroke-width: 3; }
  #drawing svg g.node.reject ellipse:first-of-type,
  #drawing svg g.node.reject circle:first-of-type { fill: #ef9a9a; stroke-width: 3; }
  #drawing svg g.edge.active path { stroke: var(--used); stroke-width: 3.2; }
  #drawing svg g.edge.active polygon { fill: var(--used); stroke: var(--used); }
  #drawing svg g.edge.active text { fill: var(--used); font-weight: bold; }
  label { font-weight: 600; font-size: .9rem; }
  .row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 8px; }
  input[type=text] { flex: 1 1 140px; min-width: 0; padding: 8px 10px; font: 1.05rem ui-monospace, Consolas, monospace;
                     border: 1px solid var(--border); border-radius: 6px; background: var(--bg); color: var(--text); }
  button, select { font: inherit; padding: 7px 12px; border-radius: 6px; border: 1px solid var(--border);
                   background: var(--card); color: var(--text); cursor: pointer; }
  button.primary { background: var(--accent); color: var(--accent-text); border-color: var(--accent); font-weight: 600; }
  button:disabled { opacity: .45; cursor: not-allowed; }
  button:focus-visible, input:focus-visible, select:focus-visible { outline: 3px solid var(--accent); outline-offset: 1px; }
  #tape { display: flex; flex-wrap: wrap; gap: 4px; margin: 12px 0 4px; min-height: 40px; }
  #tape span { min-width: 34px; height: 38px; display: inline-flex; align-items: center; justify-content: center;
               border: 1px solid var(--border); border-radius: 5px; font: 1.1rem ui-monospace, Consolas, monospace; }
  #tape span.done { background: var(--visited); color: #10213f; }
  #tape span.last { background: var(--current); color: #3a2c00; border-color: var(--used); font-weight: bold; }
  #tape span.empty { border-style: dashed; color: var(--muted); font-family: inherit; font-size: .9rem; padding: 0 10px; }
  #status { margin-top: 10px; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border);
            font-weight: 600; background: var(--bg); }
  #status.accept { border-color: var(--ok); color: var(--ok); }
  #status.reject { border-color: var(--ko); color: var(--ko); }
  #config { color: var(--muted); margin-top: 8px; font-size: .95rem; }
  #log { list-style: none; margin: 0; padding: 0; max-height: 220px; overflow: auto; font-size: .92rem; }
  #log li { padding: 4px 8px; border-radius: 5px; cursor: pointer; }
  #log li:hover { background: var(--bg); }
  #log li.now { background: var(--current); color: #3a2c00; font-weight: 600; }
  #error { color: var(--ko); font-weight: 600; min-height: 1.3em; margin-top: 6px; }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: .85rem; color: var(--muted); margin-top: 8px; }
  .legend i { display: inline-block; width: 14px; height: 14px; border-radius: 50%; border: 1px solid #555;
              vertical-align: -2px; margin-right: 5px; }
  .legend i.edge { border-radius: 2px; border: 0; height: 4px; vertical-align: 3px; width: 20px; background: var(--used); }
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <div class="sub">Saisissez un mot, puis avancez pas à pas (ou lancez la lecture automatique).</div>
</header>
<main>
  <section class="card" aria-label="Automate">
    <h2>Automate</h2>
    <div id="drawing">__SVG__</div>
    <div class="legend">
      <span><i style="background:var(--current)"></i>état courant</span>
      <span><i style="background:var(--visited)"></i>état déjà visité</span>
      <span><i class="edge"></i>transition utilisée</span>
      <span><i style="background:#a5d6a7"></i>accepté</span>
      <span><i style="background:#ef9a9a"></i>rejeté</span>
    </div>
  </section>
  <section class="card" aria-label="Exécution">
    <h2>Exécution</h2>
    <label for="word">Mot à tester (laisser vide pour le mot vide)</label>
    <div class="row">
      <input id="word" type="text" value="__WORD__" autocomplete="off" spellcheck="false" aria-describedby="error">
      <button id="load" class="primary" type="button">Charger le mot</button>
    </div>
    <div id="error" role="alert"></div>
    <div id="tape" aria-label="Ruban"></div>
    <div class="row">
      <button id="first" type="button" aria-label="Revenir au début" title="Début">⏮</button>
      <button id="prev" type="button" aria-label="Étape précédente" title="Précédent (←)">◀ Précédent</button>
      <button id="next" type="button" aria-label="Étape suivante" title="Suivant (→)">Suivant ▶</button>
      <button id="last" type="button" aria-label="Aller à la fin" title="Fin">⏭</button>
    </div>
    <div class="row">
      <button id="play" type="button">▶ Lecture automatique</button>
      <label for="speed" style="font-weight:400">Vitesse</label>
      <select id="speed">
        <option value="1600">lente</option>
        <option value="900" selected>normale</option>
        <option value="350">rapide</option>
      </select>
    </div>
    <div id="status" role="status" aria-live="polite"></div>
    <div id="config"></div>
    <h2 style="margin-top:14px">Déroulement</h2>
    <ol id="log"></ol>
  </section>
</main>
<script type="application/json" id="automaton-data">__DATA__</script>
<script>
"use strict";
(function () {
  const D = JSON.parse(document.getElementById("automaton-data").textContent);
  const $ = (id) => document.getElementById(id);
  const label = {};
  D.states.forEach((s) => { label[s.id] = s.label; });
  const finals = new Set(D.finals);
  const alphabet = new Set(D.alphabet);

  // --- the drawing: map each state / edge to its SVG group ---------------
  const nodeEl = {}, edgeEl = {};
  document.querySelectorAll("#drawing g.node").forEach((g) => {
    nodeEl[g.querySelector("title").textContent.trim()] = g;
  });
  document.querySelectorAll("#drawing g.edge").forEach((g) => {
    edgeEl[g.querySelector("title").textContent.trim()] = g;
  });

  // --- simulation (same algorithm as ExtendedFA.run) ---------------------
  const out = {};              // "state|letter" -> [targets]  ("" = epsilon)
  D.edges.forEach(([s, a, t]) => { (out[s + "|" + a] = out[s + "|" + a] || []).push(t); });

  function closure(set, used) {
    const seen = new Set(set), stack = [...set];
    while (stack.length) {
      const s = stack.pop();
      (out[s + "|"] || []).forEach((t) => {
        used.add(s + "->" + t);
        if (!seen.has(t)) { seen.add(t); stack.push(t); }
      });
    }
    return seen;
  }

  function simulate(word) {
    const used0 = new Set();
    let config = closure(new Set([D.initial]), used0);
    const steps = [{ config, used: used0, letter: null }];
    for (let i = 0; i < word.length; i++) {
      const used = new Set(), moved = new Set();
      config.forEach((s) => {
        (out[s + "|" + word[i]] || []).forEach((t) => { moved.add(t); used.add(s + "->" + t); });
      });
      config = closure(moved, used);
      steps.push({ config, used, letter: word[i] });
      if (config.size === 0) break;
    }
    const last = steps[steps.length - 1];
    const read = steps.length - 1 === word.length && last.config.size > 0;
    const accepted = read && [...last.config].some((s) => finals.has(s));
    return { word, steps, accepted, blockedAt: read ? null : steps.length - 2 };
  }

  // --- display -----------------------------------------------------------
  let run = null, k = 0, timer = null;

  const names = (set) => "{" + [...set].map((s) => label[s]).sort().join(", ") + "}";
  const show = (set) => (set.size === 0 ? "∅" : set.size === 1 ? label[[...set][0]] : names(set));

  function stopPlay() {
    if (timer) { clearInterval(timer); timer = null; }
    $("play").textContent = "▶ Lecture automatique";
  }

  function render() {
    Object.values(nodeEl).forEach((g) => g.classList.remove("visited", "current", "accept", "reject"));
    Object.values(edgeEl).forEach((g) => g.classList.remove("active"));
    const tape = $("tape");
    tape.innerHTML = "";
    if (!run) {
      $("status").textContent = "Chargez un mot pour commencer.";
      $("status").className = "";
      $("config").textContent = "";
      $("log").innerHTML = "";
      ["first", "prev", "next", "last", "play"].forEach((b) => { $(b).disabled = true; });
      return;
    }
    const n = run.steps.length - 1;
    if (run.word.length === 0) {
      const e = document.createElement("span");
      e.className = "empty"; e.textContent = "mot vide (ε)";
      tape.appendChild(e);
    }
    [...run.word].forEach((c, i) => {
      const e = document.createElement("span");
      e.textContent = c;
      if (i < k) e.className = i === k - 1 ? "last" : "done";
      tape.appendChild(e);
    });
    for (let i = 0; i <= k; i++) run.steps[i].config.forEach((s) => nodeEl[s] && nodeEl[s].classList.add("visited"));
    const now = run.steps[k];
    now.config.forEach((s) => nodeEl[s] && nodeEl[s].classList.add("current"));
    now.used.forEach((key) => edgeEl[key] && edgeEl[key].classList.add("active"));

    const finished = k === n;
    let text, cls = "";
    if (!finished) {
      text = k === 0 ? "Configuration initiale." : "Après la lettre « " + now.letter + " » (" + k + "/" + run.word.length + ").";
    } else if (run.accepted) {
      text = "✔ Mot accepté : un état final est atteint après la dernière lettre.";
      cls = "accept";
      now.config.forEach((s) => { if (finals.has(s) && nodeEl[s]) nodeEl[s].classList.replace("current", "accept"); });
    } else if (run.blockedAt !== null) {
      const where = run.blockedAt === 0 ? "dès la première lettre" : "après " + run.blockedAt + " lettre(s)";
      text = "✘ Mot rejeté : aucune transition possible " + where + " (lettre « " + run.word[run.blockedAt] + " »).";
      cls = "reject";
    } else {
      text = "✘ Mot rejeté : le mot est lu en entier mais aucun état final n'est atteint.";
      cls = "reject";
      now.config.forEach((s) => nodeEl[s] && nodeEl[s].classList.replace("current", "reject"));
    }
    $("status").textContent = text;
    $("status").className = cls;
    $("config").textContent = "États actifs : " + show(now.config) + "   —   étape " + k + " / " + n;

    const log = $("log");
    log.innerHTML = "";
    run.steps.forEach((st, i) => {
      const li = document.createElement("li");
      li.textContent = i === 0 ? "début : " + show(st.config)
                               : i + ". lire « " + st.letter + " » → " + show(st.config);
      if (i === k) li.className = "now";
      li.addEventListener("click", () => { stopPlay(); k = i; render(); });
      log.appendChild(li);
    });
    $("first").disabled = $("prev").disabled = k === 0;
    $("next").disabled = $("last").disabled = finished;
    $("play").disabled = false;
  }

  function load() {
    stopPlay();
    const word = $("word").value.trim();
    const bad = [...word].find((c) => !alphabet.has(c));
    if (bad !== undefined) {
      $("error").textContent = "Le symbole « " + bad + " » n'est pas dans l'alphabet {" + [...alphabet].join(", ") + "}.";
      return;
    }
    $("error").textContent = "";
    run = simulate(word);
    k = 0;
    render();
  }

  function go(delta) {
    if (!run) return;
    const n = run.steps.length - 1;
    k = Math.max(0, Math.min(n, k + delta));
    render();
  }

  $("load").addEventListener("click", load);
  $("word").addEventListener("keydown", (e) => { if (e.key === "Enter") load(); });
  $("next").addEventListener("click", () => { stopPlay(); go(1); });
  $("prev").addEventListener("click", () => { stopPlay(); go(-1); });
  $("first").addEventListener("click", () => { stopPlay(); k = 0; render(); });
  $("last").addEventListener("click", () => { stopPlay(); if (run) { k = run.steps.length - 1; render(); } });
  $("play").addEventListener("click", () => {
    if (timer) { stopPlay(); return; }
    if (!run) return;
    if (k === run.steps.length - 1) { k = 0; render(); }
    $("play").textContent = "⏸ Pause";
    timer = setInterval(() => {
      if (k >= run.steps.length - 1) { stopPlay(); return; }
      go(1);
      if (k >= run.steps.length - 1) stopPlay();
    }, parseInt($("speed").value, 10));
  });
  $("speed").addEventListener("change", () => { if (timer) { stopPlay(); $("play").click(); } });
  document.addEventListener("keydown", (e) => {
    if (e.target && e.target.tagName === "INPUT") return;
    if (e.key === "ArrowRight") { stopPlay(); go(1); }
    if (e.key === "ArrowLeft") { stopPlay(); go(-1); }
  });

  load();
})();
</script>
</body>
</html>
"""
