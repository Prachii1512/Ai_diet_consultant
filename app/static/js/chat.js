(function () {
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const toggle = document.getElementById("chat-toggle");
  const panel = document.getElementById("chat-panel");
  const log = document.getElementById("chat-log");
  const text = document.getElementById("chat-text");
  const send = document.getElementById("chat-send");
  const history = [];

  function add(role, content) {
    const d = document.createElement("div");
    d.className = "msg " + (role === "user" ? "user" : "bot");
    d.textContent = content;
    log.append(d);
    log.scrollTop = log.scrollHeight;
  }

  toggle.addEventListener("click", () => {
    panel.classList.toggle("hidden");
    if (!log.children.length) add("model", "Hi! Ask me anything about Indian food, protein, calories or healthy habits.");
  });

  async function ask() {
    const message = text.value.trim();
    if (!message) return;
    text.value = "";
    add("user", message);
    send.disabled = true;
    try {
      const res = await fetch("/chat", {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-TOKEN": csrf, "X-Requested-With": "fetch" },
        body: JSON.stringify({ message, history }),
      });
      const data = await res.json();
      const reply = data.reply || data.error || "Something went wrong.";
      add("model", reply);
      if (data.reply) {
        history.push({ role: "user", text: message }, { role: "model", text: reply });
      }
    } catch (e) {
      add("model", "Network error. Please try again.");
    } finally {
      send.disabled = false;
      text.focus();
    }
  }

  send.addEventListener("click", ask);
  text.addEventListener("keydown", (e) => { if (e.key === "Enter") ask(); });
})();