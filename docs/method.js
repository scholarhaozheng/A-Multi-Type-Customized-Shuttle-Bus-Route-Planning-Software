"use strict";

(() => {
  const figure = document.querySelector(".search-figure");
  if (!figure) return;
  const controls = figure.querySelector(".search-controls");
  const tokens = [...figure.querySelectorAll("[data-token]")];
  const pool = figure.querySelector(".removed-pairs");
  const play = figure.querySelector(".search-play");
  const playLabel = play.querySelector("span");
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const layouts = [
    {P1:[17,41], P2:[39,41], D1:[61,41], D2:[83,41], P3:[17,266], P4:[39,266], D3:[61,266], D4:[83,266]},
    {P1:[17,41], P2:[23,151], D1:[61,41], D2:[40,151], P3:[60,151], P4:[39,266], D3:[77,151], D4:[83,266]},
    {P1:[17,41], D1:[39,41], P3:[61,41], D3:[83,41], P2:[17,266], D2:[39,266], P4:[61,266], D4:[83,266]}
  ];
  const stages = [
    {
      title: "Select two active routes",
      description: "For each candidate, sample removal and insertion operators from their current weights, then select two nonempty routes.",
      note: "This illustration exchanges request 2 with request 3. Vehicle 3 and its requests remain unchanged.",
      announcement: "Initial routes. Vehicle 1: P1, P2, D1, D2. Vehicle 2: P3, P4, D3, D4."
    },
    {
      title: "Remove complete request pairs",
      description: "Remove both pickup and delivery visits for the selected requests. Each route keeps the relative order of its remaining visits.",
      note: "The removal pool holds P2 with D2, and P3 with D3. It represents unassigned visits, not a transfer location.",
      announcement: "Remove requests 2 and 3. Vehicle 1 retains P1, D1. Vehicle 2 retains P4, D4."
    },
    {
      title: "Reinsert on the other route",
      description: "Test pickup and delivery positions on the receiving route. Preserve pickup-before-delivery order and check loads, time windows and return limits.",
      note: "The illustrated exchange is feasible: V1 now serves requests 1 and 3; V2 serves requests 2 and 4.",
      announcement: "Feasible candidate. Vehicle 1: P1, D1, P3, D3. Vehicle 2: P2, D2, P4, D4."
    },
    {
      title: "Evaluate the candidate batch",
      description: "Generate several candidates from the same current plan. Compare feasible alternatives using tabu memory and the best-score aspiration rule.",
      note: "This exchange is one candidate. Selection depends on the other candidates and the search memory.",
      announcement: "Candidate evaluation. The exchange is one candidate in a batch; its acceptance is not specified."
    }
  ];
  let step = 0;
  let timer;
  let playing = false;

  function stop() {
    clearTimeout(timer);
    timer = undefined;
    playing = false;
    playLabel.textContent = "Play sequence";
    play.setAttribute("aria-pressed", "false");
  }

  function show(nextStep) {
    const previous = tokens.map(token => token.getBoundingClientRect());
    tokens.forEach(token => token.getAnimations().forEach(animation => animation.cancel()));
    step = nextStep;
    tokens.forEach(token => {
      const position = layouts[Math.min(step, 2)][token.dataset.token];
      token.style.left = `${position[0]}%`;
      token.style.top = `${position[1]}px`;
      token.classList.toggle("exchanged", ["P2", "D2", "P3", "D3"].includes(token.dataset.token));
    });
    const current = tokens.map(token => token.getBoundingClientRect());
    if (!reducedMotion.matches) {
      tokens.forEach((token, index) => {
        const x = previous[index].left - current[index].left;
        const y = previous[index].top - current[index].top;
        if (Math.abs(x) + Math.abs(y) < 1) return;
        token.animate([
          {transform: `translate(${x}px, ${y}px)`},
          {transform: "translate(0, 0)"}
        ], {duration: 650, easing: "cubic-bezier(.22,.7,.25,1)"});
      });
    }
    pool.classList.toggle("has-requests", step === 1);
    controls.querySelectorAll("[data-step]").forEach(button => {
      button.setAttribute("aria-pressed", String(Number(button.dataset.step) === step));
    });
    document.getElementById("method-stage-title").textContent = stages[step].title;
    document.getElementById("method-stage-description").textContent = stages[step].description;
    document.getElementById("method-stage-note").textContent = stages[step].note;
    document.getElementById("method-status").textContent = stages[step].announcement;
    figure.dataset.stage = step;
  }

  controls.addEventListener("click", event => {
    const button = event.target.closest("[data-step]");
    if (!button) return;
    stop();
    show(Number(button.dataset.step));
  });

  function advance() {
    if (step === stages.length - 1) { stop(); return; }
    show(step + 1);
    timer = setTimeout(advance, 3000);
  }

  play.addEventListener("click", () => {
    if (playing) { stop(); return; }
    playing = true;
    playLabel.textContent = "Pause sequence";
    play.setAttribute("aria-pressed", "true");
    show(0);
    timer = setTimeout(advance, 2000);
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  const observer = new IntersectionObserver(entries => {
    if (!entries[0].isIntersecting) stop();
  });
  observer.observe(figure);
  reducedMotion.addEventListener("change", () => {
    stop();
    tokens.forEach(token => token.getAnimations().forEach(animation => animation.cancel()));
  });
  controls.hidden = false;
  figure.classList.add("enhanced");
})();
