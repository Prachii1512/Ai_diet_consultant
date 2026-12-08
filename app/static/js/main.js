// Auto-dismiss flash messages (errors stay longer)
document.querySelectorAll(".flash").forEach((el) => {
  setTimeout(() => el.remove(), el.classList.contains("danger") ? 12000 : 8000);
});

// Live BMI preview + instant client-side feedback (layer 1 of validation)
(function () {
  const h = document.getElementById("height_cm");
  const w = document.getElementById("weight_kg");
  const t = document.getElementById("target_weight_kg");
  if (!h || !w || !t) return;

  const bmi = (kg, cm) => (kg > 0 && cm > 0 ? (kg / (cm / 100) ** 2).toFixed(1) : "-");
  function update() {
    const height = parseFloat(h.value);
    document.getElementById("bmi-now").textContent = bmi(parseFloat(w.value), height);
    const tb = bmi(parseFloat(t.value), height);
    const tEl = document.getElementById("bmi-target");
    tEl.textContent = tb;
    tEl.style.color = tb !== "-" && parseFloat(tb) < 18.5 ? "#c62828" : "";
  }
  [h, w, t].forEach((el) => el.addEventListener("input", update));
  update();
})();

// Prevent double submit while the AI is generating a plan
const genForm = document.getElementById("generate-form");
if (genForm) {
  genForm.addEventListener("submit", () => {
    const btn = document.getElementById("generate-btn");
    btn.disabled = true;
    btn.textContent = "Generating your plan... (10-20 seconds)";
  });
}