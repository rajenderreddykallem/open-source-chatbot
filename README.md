# Open-Source LLM Chatbot

A ChatGPT-style chatbot website built step by step with open-source models from Hugging Face, Flask and plain HTML/JS. It runs entirely on CPU.

| Step | Folder | What it shows |
|------|--------|---------------|
| 1 | `step1-cli-blenderbot/` | Terminal chatbot with BlenderBot-400M (seq2seq) and a hand-built history string |
| 2 | `step2-chat-templates/` | Terminal chatbot with SmolLM2-360M-Instruct and `apply_chat_template` |
| 3 | `step3-flask-web/` | Flask back end (`/chatbot`) plus a separate HTML/JS front end, with CORS |
| 4 | `step4-flask-app/` | One Flask app serving the chat page and the API, plus a side-by-side model comparison at `/compare` |

What I learned at each step is in [LEARNINGS.md](LEARNINGS.md).

## Run it

```bash
python -m venv my_env
my_env/Scripts/activate        # Windows; on macOS/Linux: source my_env/bin/activate
pip install -r requirements.txt
python step4-flask-app/app.py
```

Then open:

- http://localhost:5000/ for the chat page (SmolLM2)
- http://localhost:5000/compare to send one prompt to both models side by side

The first run downloads the models from Hugging Face (about 700 MB each; BlenderBot is downloaded the first time you use it).

## API

`POST /chatbot` with JSON `{"prompt": "Hello", "model": "smollm2"}` (`model` is `smollm2` or `blenderbot`, default `smollm2`). The reply is plain text. `POST /reset` clears the conversation history.

## Limitations

- Conversation history is kept in the server process and shared by everyone using it, so this is a single-user demo.
- Small models (360M-400M parameters) are fast on CPU but make mistakes and cut replies off at the token limit.
