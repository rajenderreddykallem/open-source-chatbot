# Learnings

## Step 1: CLI chatbot (BlenderBot-400M-distill)
- A chatbot is a tokenizer plus a model in a loop. Context is just text you re-send each turn.
- Hand-built `User:/Bot:` prompts are fragile; BlenderBot isn't trained on that format.

## Step 2: Chat templates (SmolLM2-360M-Instruct)
- `tokenizer.apply_chat_template` turns a list of role/content messages into the exact format the model was trained on.
- Keep the system message pinned and slice only the rest: `[messages[0]] + messages[1:][-10:]`.
- `max_length` without `truncation=True` does nothing. Truncating a chat prompt would also cut the system message.
- Small models (360M) are fast on CPU but shaky on facts and ignore length hints; `max_new_tokens` cuts replies mid-sentence.

## Step 3: Flask back end + web front end
- Back end (`backend/app.py`): loads the model once at startup, exposes `POST /chatbot` (JSON `{"prompt": ...}` in, text out) and `POST /reset`.
- Front end (`frontend/index.html`): plain HTML/JS using `fetch`. It is served from a different origin (port 8000) than the API (port 5000), so the browser blocks calls unless the server sends CORS headers. `flask_cors.CORS(app)` fixes that.
- The model takes a while to load, so the API refuses connections until startup finishes. The UI shows "Could not reach the back end" if you send too early.
- History is one global list in the server process: fine for a single-user demo, but two browser tabs would share one conversation. A real app needs per-session history.
- Model output is inserted with `textContent`, never `innerHTML`, so generated text can't inject HTML.
- Run it: start `backend/app.py`, then serve `frontend/` (`python -m http.server 8000`) and open http://localhost:8000.

## Step 4: One Flask app serves the page and the API
- Flask looks for HTML in `templates/` (`render_template`) and for CSS/JS/images in `static/` (`url_for('static', ...)`).
- Serving the page and the API from the same origin means the JS can call a relative URL (`/chatbot`), so CORS is no longer needed for this setup (kept for now).
- The chat page (`templates/index.html`, `static/css/chat.css`, `static/js/chat.js`, `static/favicon.svg`) is written from scratch: no image files, avatars are CSS circles, Enter sends and Shift+Enter adds a line, and failures show a readable error bubble.
- A page template is cached by Flask outside debug mode, so restart the server after editing HTML.
- Small-model caveat: asked for three open-source LLMs, SmolLM2-360M listed OpenCL and TensorFlow and wrongly called PyTorch Facebook's... hallucination is expected at this size.

## Step 4b: Side-by-side comparison (/compare)
- `app.py` now holds two bot classes (SmolLM2 via chat template, BlenderBot via hand-built history). `POST /chatbot` takes an optional `"model"` (`smollm2` default, `blenderbot`).
- Models load lazily on first use; each has its own history and a lock so concurrent requests can't corrupt it.
- `/compare` sends one prompt to both models in parallel (`Promise.all`) and shows each reply with its latency.
- Observed: for "capital of France?", SmolLM2 answered correctly in ~4s; BlenderBot (9s, with leftover history from an earlier test) replied off-topic. Instruction-tuned chat-template models follow questions far better than the older chit-chat model.
