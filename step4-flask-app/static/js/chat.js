const messages = document.getElementById("messages");
const form = document.getElementById("form");
const input = document.getElementById("input");
const sendButton = document.getElementById("send");
const resetButton = document.getElementById("reset");

const AVATAR_LABEL = { user: "You", bot: "AI", error: "!" };

// Adds one chat row. Text is set with textContent so model output is never parsed as HTML.
function addMessage(role, text) {
  const row = document.createElement("div");
  row.className = `row row--${role}`;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = AVATAR_LABEL[role];

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  if (text) bubble.textContent = text;

  row.append(avatar, bubble);
  messages.appendChild(row);
  messages.scrollTop = messages.scrollHeight;
  return { row, bubble };
}

function addTypingIndicator() {
  const { row, bubble } = addMessage("bot", "");
  const dots = document.createElement("span");
  dots.className = "typing";
  dots.innerHTML = "<span></span><span></span><span></span>";
  bubble.appendChild(dots);
  return row;
}

async function askBot(prompt) {
  const response = await fetch("/chatbot", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt }),
  });
  const body = await response.text();
  if (!response.ok) throw new Error(`Server returned ${response.status}: ${body}`);
  return body;
}

async function sendMessage(prompt) {
  addMessage("user", prompt);
  const typing = addTypingIndicator();
  sendButton.disabled = true;
  try {
    const reply = await askBot(prompt);
    typing.remove();
    addMessage("bot", reply);
  } catch (err) {
    typing.remove();
    addMessage("error", `Could not reach the back end: ${err.message}`);
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const prompt = input.value.trim();
  if (!prompt || sendButton.disabled) return;
  input.value = "";
  input.style.height = "auto";
  sendMessage(prompt);
});

// Enter sends, Shift+Enter inserts a new line.
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

// Grow the textarea with its content.
input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
});

resetButton.addEventListener("click", async () => {
  await fetch("/reset", { method: "POST" }).catch(() => {});
  messages.innerHTML = "";
  input.focus();
});
