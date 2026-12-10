/* ClaimShield site. Renders every figure from window.CS_DATA (built by
   scripts/11_site_data.py), then drives the chapters with GSAP ScrollTrigger. */
(function () {
  "use strict";
  const D = window.CS_DATA;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const inr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
  const rs = (v) => "₹" + inr.format(Math.round(v));
  const pct = (v) => (v == null || Number.isNaN(v) ? "n/a" : Math.round(v * 100) + "%");
  const get = (path) => path.split(".").reduce((o, k) => (o == null ? o : o[k]), D);
  const fmt = (v, f) => (f === "rs" ? rs(v) : f === "int" || typeof v === "number" ? inr.format(v) : v);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* ---------- 1. fill figures ---------- */
  $$("[data-k]").forEach((el) => {
    const v = get(el.dataset.k);
    if (v == null) return;
    el.dataset.value = typeof v === "number" ? v : "";
    el.textContent = fmt(v, el.dataset.fmt);
  });

  const S = D.sheet;

  /* ---------- 2. chapter II: the bill ---------- */
  const billBody = $("#bill-table tbody");
  billBody.innerHTML = S.bill.map((b) =>
    `<tr class="${b.category === "room" ? "is-room" : ""}"><td>${esc(b.description)}</td><td class="num">${rs(b.amount)}</td></tr>`).join("");

  /* ---------- 3. chapter III: the deduction sheet ---------- */
  const strikePath = (i) => {
    // a hand stroke, slightly different per line, drawn in a 0..100 x 0..20 box
    const w = [[2, 12, 34, 8, 66, 13, 98, 9], [1, 9, 30, 13, 70, 7, 99, 11], [2, 11, 40, 7, 62, 14, 98, 8]][i % 3];
    return `M${w[0]} ${w[1]} C ${w[2]} ${w[3]}, ${w[4]} ${w[5]}, ${w[6]} ${w[7]}`;
  };
  $("#sheet-rows").innerHTML = S.deductions.map((d, i) => {
    const bad = d.verdict !== "valid";
    const note = bad
      ? `<span class="verdict">${d.verdict === "partially_valid" ? "Partly wrong" : "Not supported"}</span><br>${esc(d.explanation)}${d.citation ? ` <span class="cite">${esc(d.citation)}</span>` : ""}`
      : `<svg class="tick" viewBox="0 0 24 24" aria-hidden="true"><path pathLength="1" d="M3 13 L9 19 L21 4"/></svg><span class="verdict">Holds</span><br>${esc(d.explanation)}`;
    return `<li class="sheet-row ${bad ? "is-bad" : "is-ok"}" data-rec="${d.recoverable}">
      <div class="row-main">
        <span class="row-item">${esc(d.bill_line)}</span>
        <span class="row-amt">${rs(d.amount)}</span>
        <span class="row-reason">${esc(d.reason)}</span>
        ${bad ? `<svg class="strike" viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="${strikePath(i)}"/></svg>` : ""}
      </div>
      <p class="row-note">${note}</p>
    </li>`;
  }).join("");
  const tallyEl = $("#tally");
  const setTally = (v) => { tallyEl.textContent = rs(v); };

  /* ---------- 4. chapter IV: the ledger ---------- */
  $("#ledger tbody").innerHTML = D.awards.ledger.map((a) => {
    const share = a.deducted > 0 ? Math.min(1, a.set_aside / a.deducted) : 0;
    return `<tr class="${a.id === S.id ? "is-peak" : ""}">
      <td>${a.id}</td><td class="col-ins">${esc(a.insurer)}</td><td>${esc(a.diagnosis)}</td>
      <td class="num">${rs(a.deducted)}</td><td class="num ${a.set_aside ? "" : "zero"}">${rs(a.set_aside)}</td>
      <td class="col-bar"><span class="bar"><i style="--v:${share.toFixed(3)}"></i></span></td></tr>`;
  }).join("");

  /* ---------- 5. chapter V: results ---------- */
  const P = S.predictions || {};
  const lines = [];
  const gold = S.total_recoverable;
  const labelOf = { base: "Qwen3.5-4B, untrained", base3shot: "Qwen3.5-4B, three examples", reference: "Qwen3.5-397B, untrained", pilot: "ClaimShield pilot, 21 steps", claimshield: "ClaimShield v1, 4B", followup: "ClaimShield v2, 4B" };
  ["base", "base3shot", "reference", "pilot", "claimshield", "followup"].forEach((k) => {
    const p = P[k];
    if (!p) return;
    if (!p.valid_json) {
      lines.push(`<li><span class="who">${labelOf[k]}</span><span class="amt">no answer</span><span class="what">Did not finish a valid audit within the 2,048-token budget.</span></li>`);
      return;
    }
    const right = S.deductions.filter((d) => p.verdicts[d.line_id] === d.verdict).length;
    lines.push(`<li><span class="who">${labelOf[k]}</span><span class="amt">${rs(p.total)}</span><span class="what">${right} of ${S.deductions.length} verdicts right.</span></li>`);
  });
  lines.push(`<li class="is-gold"><span class="who">The Ombudsman</span><span class="amt">${rs(gold)}</span><span class="what">Three deductions set aside, one upheld.</span></li>`);
  $("#same-sheet").innerHTML = lines.join("");

  const splitTitle = {
    awards3: ["Real Ombudsman awards, fresh set", "awards3"],
    awards2: ["Real Ombudsman awards, blind set", "awards2"],
    awards: ["Real Ombudsman awards, development set", "awards"],
    test: ["Synthetic held-out test", "test"],
    test_hi: ["Synthetic test, Hindi letters", "test_hi"],
  };
  const res = D.results || {};
  const sysName = { reference: "Qwen3.5-397B", pilot: "the pilot", claimshield: "ClaimShield v1", followup: "ClaimShield v2", base3shot: "the 3-shot 4B" };
  const pfmt = (p) => (p < 0.001 ? "below 0.001" : p.toFixed(p < 0.01 ? 3 : 2));
  const mcLine = (split) => {
    const parts = Object.entries(D.mcnemar || {})
      .filter(([k]) => k.endsWith("_vs_base/" + split))
      .map(([k, v]) => {
        const sys = k.split("_vs_base")[0];
        return `${sysName[sys] || sys} right where the untrained 4B was wrong on ${v.a_wrong_b_right} deductions, the reverse on ${v.a_right_b_wrong} (exact McNemar p ${pfmt(v.p_value)})`;
      });
    return parts.length ? `<p class="res-note">Paired with the untrained 4B on the same deductions: ${parts.join("; ")}.</p>` : "";
  };
  const shortName = { base: "4B, untrained", base3shot: "4B, three examples", reference: "397B, untrained", pilot: "ClaimShield pilot", claimshield: "ClaimShield v1", followup: "ClaimShield v2" };
  const gap = (() => {
    const f = (k, s) => (res[k] || []).find((r) => r.system === s);
    const b3 = f("awards3", "base"), o3 = f("awards3", D.released), r3 = f("awards3", "reference");
    const t3 = (D.mcnemar || {})[D.released + "_vs_base/awards3"];
    const b2 = f("awards2", "base"), o2 = f("awards2", D.released);
    const t2 = (D.mcnemar || {})[D.released + "_vs_base/awards2"];
    if (!b3 || !o3 || !t3) return "";
    const sig = (t) => (t.p_value < 0.05 ? "a real difference" : "too close to call on this many cases");
    return `<p class="res-plain">The honest result first. On ${o3.cases} real awards collected after the model was finished, and labelled before any model saw them, it gets ${pct(o3.deduction_fully_correct)} of deductions fully right against ${pct(b3.deduction_fully_correct)} for the untrained 4B: ${sig(t3)} (exact McNemar p ${pfmt(t3.p_value)})${r3 ? `, level with the 397B model (${pct(r3.deduction_fully_correct)})` : ""}. Its figure for what the policyholder is owed is off by ${rs(o3.total_recoverable_mae)} on average, against ${rs(b3.total_recoverable_mae)}.${b2 && o2 && t2 ? ` On an earlier, smaller blind set of ${o2.cases} awards the gain was ${pct(o2.deduction_fully_correct)} against ${pct(b2.deduction_fully_correct)}, ${sig(t2)}.` : ""} Real awards stay much harder than synthetic cases: many turn on whether a charge was &ldquo;reasonable and customary&rdquo;, which no clause settles.</p>`;
  })();
  $("#results").innerHTML = gap + Object.keys(splitTitle).filter((s) => res[s]).map((s) => {
    const rows = res[s];
    const n = rows.reduce((a, r) => (r.cases > a.cases ? r : a), rows[0]);
    const sub = s === "awards3"
      ? `${n.cases} awards (2012-16 books and April 2021), ${n.deductions} deductions. Collected after the model was released; labels frozen before any model was run; used for nothing else.`
      : s === "awards2"
      ? `${n.cases} different awards, ${n.deductions} deductions. Labels fixed before any local model was run on them; used once, to choose the released model.`
      : s === "awards"
      ? `${n.cases} awards, ${n.deductions} deductions. Labels from the Ombudsman's decisions. Its errors shaped v2's training data, so v2's score here is optimistic.`
      : `${inr.format(n.cases)} cases, ${inr.format(n.deductions)} deductions; half from policies never seen in training.`;
    return `<section class="res-block"><h3>${splitTitle[s][0]}</h3><p class="res-sub">${sub}</p>
      <table class="res-table"><thead><tr><th scope="col">System</th><th scope="col">Verdict F1</th><th scope="col">Rupees exact</th><th scope="col" class="hide-sm">Clause cited</th><th scope="col">Fully right</th></tr></thead><tbody>
      ${rows.map((r) => `<tr class="${r.system === D.released ? "is-ours" : ["claimshield", "followup", "pilot"].includes(r.system) ? "is-trained" : ""}"><td>${esc(shortName[r.system] || r.label)}${r.system === D.released ? '<span class="released">released</span>' : ""}</td>
        <td><span class="f1"><span class="bar"><i style="--v:${r.verdict_macro_f1.toFixed(3)}"></i></span>${r.verdict_macro_f1.toFixed(2)}</span><span class="ci">95% CI ${r.ci_f1[0].toFixed(2)} to ${r.ci_f1[1].toFixed(2)}</span></td>
        <td>${pct(r.rupee_accuracy)}</td><td class="hide-sm">${pct(r.citation_accuracy)}</td><td>${pct(r.deduction_fully_correct)}</td></tr>`).join("")}
      </tbody></table>${mcLine(s)}</section>`;
  }).join("") + `<p class="res-note">Verdict F1 is macro-averaged over valid, invalid, partly valid and cannot-determine. &ldquo;Rupees exact&rdquo;: recoverable amount within one rupee. Same prompt, same 2,048-token budget, greedy decoding for every system. Per-row predictions and the scorer ship with the dataset.</p>`;

  /* ---------- 5b. your turn: run the audit, then reveal the Ombudsman ---------- */
  (() => {
    const cases = D.tryit || [];
    const tabs = $("#tryit-tabs");
    if (!cases.length || !tabs) { const c = $("#ch6"); if (c) c.hidden = true; return; }
    const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches || !window.gsap;
    const vName = (v) => String(v || "no answer").replace("_", " ");
    const vCls = (v) => "v-" + String(v || "no").split(" ")[0];
    const money = (v) => (v == null ? "-" : rs(v));
    const same = (r) => r.m_verdict === r.g_verdict && Math.abs((+r.m_rec || 0) - (+r.g_rec || 0)) <= 1;
    let cur = 0;
    const shortLabel = (d) => { const t = d.split("(")[0].split(",")[0].trim(); if (t.length <= 30) return t; const w = t.slice(0, 30); return w.slice(0, w.lastIndexOf(" ")) + "…"; };
    tabs.innerHTML = cases.map((c, i) =>
      `<button type="button" role="tab" class="tryit-tab" id="tt-${i}" aria-selected="${i === 0}" tabindex="${i === 0 ? 0 : -1}">${esc(shortLabel(c.diagnosis))}</button>`).join("");
    const show = (i) => {
      cur = i;
      $$(".tryit-tab", tabs).forEach((t, j) => { t.setAttribute("aria-selected", j === i); t.tabIndex = j === i ? 0 : -1; });
      const c = cases[i];
      $("#tryit-head").innerHTML = `<h3>${esc(c.diagnosis)}</h3><p>${esc(c.insurer)}, award ${esc(c.id)}, claimed ${c.claimed ? rs(c.claimed) : "amount not stated"}</p>`;
      $("#tryit-rows").innerHTML = c.rows.map((r) => `<li class="tryit-row">
          <div class="cut"><b>${rs(r.amount)} cut</b><span>Insurer's reason: ${esc(r.reason)}</span></div>
          <div class="tryit-col is-hidden" data-col="m"><span class="who">ClaimShield</span><span class="stamp ${vCls(r.m_verdict)}">${esc(vName(r.m_verdict))}</span> <span>${money(r.m_rec)} back</span><span class="why">${esc(r.m_expl)}</span></div>
          <div class="tryit-col is-hidden" data-col="g"><span class="who">The Ombudsman</span><span class="stamp ${vCls(r.g_verdict)}">${esc(vName(r.g_verdict))}</span> <span>${money(r.g_rec)} back</span><span class="match">${same(r) ? "✓ match" : "✗ miss"}</span></div>
        </li>`).join("");
      $("#tryit-run").disabled = false; $("#tryit-gold").disabled = true; $("#tryit-score").textContent = "";
      if (!still()) gsap.fromTo("#tryit-card", { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.45, ease: "power3.out" });
    };
    const reveal = (col) => {
      const els = $$(`[data-col="${col}"]`, $("#tryit-rows"));
      els.forEach((e) => e.classList.remove("is-hidden"));
      if (still()) return Promise.resolve();
      const tl = gsap.timeline();
      tl.from(els, { opacity: 0, x: -10, duration: 0.35, stagger: 0.25, ease: "power2.out" })
        .from(els.map((e) => $(".stamp", e)), { scale: 1.8, rotation: -8, opacity: 0, duration: 0.4, stagger: 0.25, ease: "back.out(2.2)" }, 0.1);
      return tl.then();
    };
    $("#tryit-run").addEventListener("click", () => {
      $("#tryit-run").disabled = true;
      reveal("m").then(() => { $("#tryit-gold").disabled = false; $("#tryit-gold").focus(); });
    });
    $("#tryit-gold").addEventListener("click", () => {
      $("#tryit-gold").disabled = true;
      const c = cases[cur], k = c.rows.filter(same).length;
      reveal("g").then(() => {
        const el = $("#tryit-score");
        el.textContent = `ClaimShield matched the Ombudsman on ${k} of ${c.rows.length} deductions.`;
        if (!still()) gsap.from(el, { opacity: 0, y: 8, duration: 0.4, ease: "power2.out" });
      });
    });
    tabs.addEventListener("click", (e) => { const b = e.target.closest(".tryit-tab"); if (b) show($$(".tryit-tab", tabs).indexOf(b)); });
    tabs.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const n = (cur + (e.key === "ArrowRight" ? 1 : cases.length - 1)) % cases.length;
      show(n); $$(".tryit-tab", tabs)[n].focus(); e.preventDefault();
    });
    show(0);
  })();

  /* ---------- 6. links (filled at release) ---------- */
  $$("[data-link]").forEach((a) => {
    const url = D.links && D.links[a.dataset.link];
    if (url) a.href = url; else { a.classList.add("is-pending"); a.removeAttribute("href"); }
  });

  /* ---------- 7. motion ---------- */
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const folio = $(".folio");
  const setFolio = (el) => {
    $(".folio-num").textContent = el.dataset.folio || "";
    $(".folio-title").textContent = el.dataset.title || "";
    folio.classList.toggle("is-on", !!el.dataset.folio);
    folio.classList.toggle("on-dark", el.classList.contains("ground-desk") || el.classList.contains("ground-ink"));
  };

  const finalState = () => {
    $$(".reveal, .lift").forEach((el) => { el.style.opacity = 1; });
    $$("[data-count]").forEach((el) => { /* already final */ });
    setTally(gold);
  };

  if (!window.gsap || !window.ScrollTrigger) { finalState(); return; }
  gsap.registerPlugin(ScrollTrigger);

  // folio follows chapters (created top to bottom)
  $$(".title-page, .chapter, .colophon").forEach((el) => {
    ScrollTrigger.create({ trigger: el, start: "top 50%", end: "bottom 50%",
      onToggle: (st) => { if (st.isActive) setFolio(el); } });
  });

  if (reduce) {
    // fewer and gentler: opacity only, nothing moves
    finalState();
    ScrollTrigger.batch(".reveal, .lift", { start: "top 92%", once: true,
      onEnter: (els) => gsap.fromTo(els, { opacity: 0.001 }, { opacity: 1, duration: 0.4, stagger: 0.05 }) });
    return;
  }

  // title page: the dek and link settle in once
  gsap.from([".dek", ".cta-link"], { opacity: 0, y: 14, duration: 0.9, ease: "power3.out", stagger: 0.08, delay: 0.25 });

  // prose reveals, short stagger
  ScrollTrigger.batch(".reveal", { start: "top 88%", once: true,
    onEnter: (els) => gsap.fromTo(els, { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: 0.7, ease: "power3.out", stagger: 0.07 }) });

  // counts inside prose (chapter I)
  $$("[data-count]").forEach((el) => {
    const end = parseFloat(el.dataset.value);
    if (!end) return;
    const o = { v: 0 };
    el.textContent = fmt(0, el.dataset.fmt);
    ScrollTrigger.create({ trigger: el, start: "top 85%", once: true,
      onEnter: () => gsap.to(o, { v: end, duration: 1.4, ease: "power2.out",
        onUpdate: () => { el.textContent = fmt(Math.round(o.v), el.dataset.fmt); } }) });
  });

  // chapter II: the bill lifts onto the page
  gsap.fromTo(".doc--bill", { opacity: 0, y: 40, rotate: 1.2 }, { opacity: 1, y: 0, rotate: -0.6, duration: 1.1, ease: "power3.out",
    scrollTrigger: { trigger: ".doc--bill", start: "top 80%", once: true } });

  // chapter III: the red pen (peak)
  const rows = $$(".sheet-row");
  const mm = gsap.matchMedia();

  const penOnRow = (tl, row, runningBefore) => {
    const strike = $(".strike path", row);
    const tick = $(".tick path", row);
    const note = $(".row-note", row);
    const rec = parseFloat(row.dataset.rec) || 0;
    if (strike) {
      tl.to(strike, { strokeDashoffset: 0, duration: 1, ease: "power1.inOut" });
      tl.to(note, { clipPath: "inset(0 0% 0 0)", duration: 1.1, ease: "none" }, "<0.25");
    } else {
      // a line that holds: the note is written, then ticked
      tl.to(note, { clipPath: "inset(0 0% 0 0)", duration: 1.1, ease: "none" });
      if (tick) tl.to(tick, { strokeDashoffset: 0, duration: 0.6, ease: "power1.inOut" }, "<0.1");
    }
    if (rec) {
      const o = { v: runningBefore };
      tl.to(o, { v: runningBefore + rec, duration: 0.7, ease: "power2.out", onUpdate: () => setTally(o.v) }, "<0.4");
    }
    tl.to({}, { duration: 0.35 });
    return runningBefore + rec;
  };

  // desktop: pin the sheet and let the scroll be the pen
  mm.add("(min-width: 761px) and (min-height: 600px)", () => {
    const fitEl = $(".audit-fit");
    const fit = () => {
      gsap.set(fitEl, { scale: 1 });
      const h = fitEl.offsetHeight, avail = window.innerHeight - 48;
      gsap.set(fitEl, { scale: Math.min(1, avail / h) });
    };
    fit();
    setTally(0);
    const tl = gsap.timeline({
      scrollTrigger: { trigger: ".audit-stage", start: "top top", end: "+=320%", pin: true, scrub: 0.6,
        onRefreshInit: fit },
    });
    tl.to({}, { duration: 0.4 });
    let run = 0;
    rows.forEach((row) => { run = penOnRow(tl, row, run); });
    tl.to(".tally-under path", { strokeDashoffset: 0, duration: 0.6 });
    tl.to("#audit-after", { opacity: 1, duration: 0.6 }, "<0.2");
    tl.to({}, { duration: 0.9 });
    return () => { gsap.set(fitEl, { clearProps: "transform" }); };
  });

  // phone: no pin; each line is marked as it reaches the middle of the screen
  mm.add("(max-width: 760px), (max-height: 599px)", () => {
    setTally(0);
    let run = 0;
    rows.forEach((row) => {
      const tl = gsap.timeline({ scrollTrigger: { trigger: row, start: "top 70%", end: "bottom 45%", scrub: 0.5 } });
      run = penOnRow(tl, row, run);
    });
    gsap.timeline({ scrollTrigger: { trigger: ".sheet-foot", start: "top 80%", end: "top 55%", scrub: 0.5 } })
      .to(".tally-under path", { strokeDashoffset: 0, duration: 1 })
      .to("#audit-after", { opacity: 1, duration: 1 }, "<");
  });

  // chapter IV: ledger rows and their bars
  gsap.set("#ledger tbody tr", { opacity: 0 });
  gsap.set("#ledger tbody .bar i", { scaleX: 0 });
  ScrollTrigger.batch("#ledger tbody tr", { start: "top 92%", once: true, interval: 0.08,
    onEnter: (trs) => {
      gsap.to(trs, { opacity: 1, duration: 0.35, stagger: 0.03, ease: "power2.out" });
      gsap.to(trs.map((t) => $(".bar i", t)), { scaleX: (i, el) => parseFloat(el.style.getPropertyValue("--v")) || 0,
        duration: 0.8, stagger: 0.03, ease: "power3.out", delay: 0.1 });
    } });

  // chapter V: result bars grow on enter
  $$(".res-table").forEach((t) => {
    const bars = $$(".bar i", t);
    gsap.set(bars, { scaleX: 0 });
    ScrollTrigger.create({ trigger: t, start: "top 85%", once: true,
      onEnter: () => gsap.to(bars, { scaleX: (i, el) => parseFloat(el.style.getPropertyValue("--v")) || 0, duration: 0.9, stagger: 0.08, ease: "power3.out" }) });
  });

  document.fonts && document.fonts.ready.then(() => ScrollTrigger.refresh());
})();
