import threading

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

import torch
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    AutoModelForSeq2SeqLM,
)

app = Flask(__name__)
CORS(app)

SYSTEM_MESSAGE = {
    "role": "system",
    "content": "You are a helpful AI assistant. Give short and concise answers in 2-3 lines.",
}


class SmolBot:
    """SmolLM2-360M-Instruct: decoder-only model driven by a chat template."""
    label = "SmolLM2-360M-Instruct"
    name = "HuggingFaceTB/SmolLM2-360M-Instruct"

    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(self.name)
        self.tokenizer.pad_token = self.tokenizer.unk_token
        self.model = AutoModelForCausalLM.from_pretrained(
            self.name, device_map="cpu", torch_dtype=torch.float32
        )
        self.reset()

    def reset(self):
        self.messages = [SYSTEM_MESSAGE]

    def reply(self, text):
        self.messages.append({"role": "user", "content": text})
        self.messages = [self.messages[0]] + self.messages[1:][-10:]
        tokenized = self.tokenizer.apply_chat_template(
            self.messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
        )
        with torch.inference_mode():
            outputs = self.model.generate(
                tokenized["input_ids"],
                attention_mask=tokenized["attention_mask"],
                max_new_tokens=100,
                temperature=0.5,
                top_p=0.8,
                do_sample=True,
                repetition_penalty=1.3,
                no_repeat_ngram_size=3,
                pad_token_id=self.tokenizer.pad_token_id,
            )
        response = self.tokenizer.decode(
            outputs[0][tokenized["input_ids"].shape[-1]:], skip_special_tokens=True
        ).strip()
        self.messages.append({"role": "assistant", "content": response})
        return response


class BlenderBot:
    """BlenderBot-400M-distill: encoder-decoder model with a hand-built history string."""
    label = "BlenderBot-400M-distill"
    name = "facebook/blenderbot-400M-distill"

    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(self.name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(self.name)
        self.reset()

    def reset(self):
        self.history = []

    def reply(self, text):
        self.history[:] = self.history[-6:]
        prompt = "\n".join(self.history) + f"\nUser: {text}\nBot:"
        inputs = self.tokenizer(
            prompt, return_tensors="pt", truncation=True, max_length=512
        )
        with torch.inference_mode():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=60,
                no_repeat_ngram_size=3,
                repetition_penalty=1.3,
                do_sample=True,
                temperature=0.6,
                top_p=0.85,
            )
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
        self.history.append(f"User: {text}")
        self.history.append(f"Bot: {response}")
        return response


BOT_CLASSES = {"smollm2": SmolBot, "blenderbot": BlenderBot}
bots = {}                                            # loaded lazily on first use
locks = {key: threading.Lock() for key in BOT_CLASSES}  # one request per model at a time


def get_bot(key):
    if key not in bots:
        print(f"Loading {BOT_CLASSES[key].name} ...")
        bots[key] = BOT_CLASSES[key]()
    return bots[key]


@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")


@app.route("/compare", methods=["GET"])
def compare():
    return render_template(
        "compare.html",
        models=[{"key": k, "label": c.label} for k, c in BOT_CLASSES.items()],
    )


@app.route("/chatbot", methods=["POST"])
def handle_prompt():
    data = request.get_json(silent=True) or {}
    input_text = (data.get("prompt") or "").strip()
    key = data.get("model", "smollm2")
    if not input_text:
        return jsonify(error="Missing 'prompt'"), 400
    if key not in BOT_CLASSES:
        return jsonify(error=f"Unknown model '{key}'"), 400
    with locks[key]:
        return get_bot(key).reply(input_text)


@app.route("/reset", methods=["POST"])
def reset():
    for bot in bots.values():
        bot.reset()
    return "ok"


if __name__ == "__main__":
    # Load the default model up front so the first chat isn't slow.
    get_bot("smollm2")
    app.run(port=5000)
