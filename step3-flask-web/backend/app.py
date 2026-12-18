from flask import Flask, request, jsonify
from flask_cors import CORS

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

model_name = "HuggingFaceTB/SmolLM2-360M-Instruct"

print("Loading model...")
tokenizer = AutoTokenizer.from_pretrained(model_name)
tokenizer.pad_token = tokenizer.unk_token
model = AutoModelForCausalLM.from_pretrained(
    model_name, device_map="cpu", torch_dtype=torch.float32
)

SYSTEM_MESSAGE = {
    "role": "system",
    "content": "You are a helpful AI assistant. Give short and concise answers in 2-3 lines.",
}
# One shared conversation: fine for a single-user demo (see LEARNINGS note).
messages = [SYSTEM_MESSAGE]

app = Flask(__name__)
CORS(app)  # allow the front-end page (a different origin) to call this API


@app.route("/")
def home():
    return "Chatbot back end is running."


@app.route("/chatbot", methods=["POST"])
def handle_prompt():
    global messages
    data = request.get_json(silent=True) or {}
    input_text = (data.get("prompt") or "").strip()
    if not input_text:
        return jsonify(error="Missing 'prompt'"), 400

    messages.append({"role": "user", "content": input_text})
    messages = [messages[0]] + messages[1:][-10:]

    tokenized = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,
    )

    with torch.inference_mode():
        outputs = model.generate(
            tokenized["input_ids"],
            attention_mask=tokenized["attention_mask"],
            max_new_tokens=100,
            temperature=0.5,
            top_p=0.8,
            do_sample=True,
            repetition_penalty=1.3,
            no_repeat_ngram_size=3,
            pad_token_id=tokenizer.pad_token_id,
        )

    response = tokenizer.decode(
        outputs[0][tokenized["input_ids"].shape[-1]:], skip_special_tokens=True
    ).strip()

    messages.append({"role": "assistant", "content": response})
    return response


@app.route("/reset", methods=["POST"])
def reset():
    global messages
    messages = [SYSTEM_MESSAGE]
    return "ok"


if __name__ == "__main__":
    app.run(port=5000)
