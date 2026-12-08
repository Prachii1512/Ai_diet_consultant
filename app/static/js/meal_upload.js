(function () {
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const input = document.getElementById("meal-image");
  const preview = document.getElementById("preview");
  const btn = document.getElementById("analyze-btn");
  const status = document.getElementById("meal-status");
  const result = document.getElementById("meal-result");
  const MAX = 5 * 1024 * 1024;
  const TYPES = ["image/jpeg", "image/png", "image/webp"];

  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;   // textContent prevents XSS
    if (cls) e.className = cls;
    return e;
  }

  input.addEventListener("change", () => {
    result.replaceChildren();
    status.textContent = "";
    const file = input.files[0];
    btn.disabled = true;
    if (!file) return;
    if (!TYPES.includes(file.type)) { status.textContent = "Please choose a JPG, PNG or WEBP image."; return; }
    if (file.size > MAX) { status.textContent = "Image is larger than 5 MB."; return; }
    preview.src = URL.createObjectURL(file);
    preview.classList.remove("hidden");
    btn.disabled = false;
  });

  btn.addEventListener("click", async () => {
    const file = input.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("image", file);
    btn.disabled = true;
    status.textContent = "Analyzing your meal...";
    result.replaceChildren();
    try {
      const res = await fetch("/meal/analyze", {
        method: "POST", body: fd, credentials: "same-origin",
        headers: { "X-CSRF-TOKEN": csrf, "X-Requested-With": "fetch" },
      });
      const data = await res.json();
      if (!res.ok) { status.textContent = data.error || data.msg || "Something went wrong."; return; }
      status.textContent = `Confidence: ${Math.round(data.confidence * 100)}% (estimates only)`;
      render(data);
    } catch (e) {
      status.textContent = "Network error. Please try again.";
    } finally {
      btn.disabled = false;
    }
  });

  function render(data) {
    const t = data.totals;
    const total = el("div", undefined, "grid4");
    [["Calories", Math.round(t.calories) + " kcal"], ["Protein", t.protein_g + " g"],
     ["Carbs", t.carbs_g + " g"], ["Fat / Fiber", t.fat_g + " / " + t.fiber_g + " g"]].forEach(([k, v]) => {
      const s = el("div", undefined, "stat");
      s.append(el("span", k), el("strong", v));
      total.append(s);
    });
    const table = el("table");
    const head = el("tr");
    ["Item", "Portion", "kcal", "Protein", "Carbs", "Fat"].forEach((h) => head.append(el("th", h)));
    table.append(head);
    data.items.forEach((i) => {
      const r = el("tr");
      [i.name, i.portion, Math.round(i.calories), i.protein_g + " g", i.carbs_g + " g", i.fat_g + " g"]
        .forEach((c) => r.append(el("td", String(c))));
      table.append(r);
    });
    result.append(total, table);
    if (data.notes) result.append(el("p", data.notes, "muted"));
  }
})();