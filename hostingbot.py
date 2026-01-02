import os
import subprocess
import random
import zipfile
import re
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# ================= CONFIG =================

API_ID = 22616533
API_HASH = "4445d2610ae485a427c634d2622d2b70"
BOT_TOKEN = "8239012080:AAG9-M_EaGFOZnpsBXS0kTOHf33jc6vEJqA"

app = Client(
    "hosting_bot_py_node_json",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)

BASE_DIR = os.getcwd()
USERS_DIR = os.path.join(BASE_DIR, "users")
os.makedirs(USERS_DIR, exist_ok=True)

user_processes = {}
create_states = {}

# ================= HELPERS =================

def get_user_dir(uid):
    path = os.path.join(USERS_DIR, str(uid))
    os.makedirs(path, exist_ok=True)
    return path

def is_supported(filename):
    return filename.endswith((".py", ".js", ".json", ".zip"))

def free_port():
    return random.randint(8000, 9000)

def install_module(module, cwd):
    subprocess.run(["pip", "install", module], cwd=cwd)

def install_requirements(cwd):
    subprocess.run(["pip", "install", "-r", "requirements.txt"], cwd=cwd)

# ================= START =================

@app.on_message(filters.command("start"))
async def start(_, message):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📁 Upload File / ZIP", callback_data="upload")],
        [InlineKeyboardButton("📝 Create File", callback_data="create")],
        [InlineKeyboardButton("📊 Status", callback_data="status")]
    ])

    await message.reply_text(
        "🔥 Python + Node + JSON Hosting Bot",
        reply_markup=keyboard
    )

# ================= CALLBACKS =================

@app.on_callback_query(filters.regex("^upload$"))
async def upload_info(_, cb):
    await cb.answer("📎 .py / .js / .json / .zip bhejo", show_alert=True)

@app.on_callback_query(filters.regex("^create$"))
async def create_start(_, cb):
    create_states[cb.from_user.id] = {"step": "filename"}
    await cb.message.reply_text("📝 Filename bhejo Example etc.py")

# ================= STATUS =================

@app.on_callback_query(filters.regex("^status$"))
async def status(_, cb):
    uid = cb.from_user.id
    procs = user_processes.get(uid, {})

    if not procs:
        await cb.answer("❌ Koi process running nahi", show_alert=True)
        return

    text = "🟢 Running:\n\n"
    buttons = []

    for name in procs:
        text += f"{name}\n"
        buttons.append([
            InlineKeyboardButton(f"🛑 Stop {name}", callback_data=f"stop_{uid}_{name}")
        ])

    await cb.message.reply_text(text, reply_markup=InlineKeyboardMarkup(buttons))

@app.on_callback_query(filters.regex("^stop_"))
async def stop(_, cb):
    _, uid, name = cb.data.split("_", 2)
    uid = int(uid)

    proc = user_processes.get(uid, {}).get(name)
    if proc:
        proc.terminate()
        del user_processes[uid][name]
        await cb.message.edit_text(f"🛑 {name} stopped")

# ================= FILE UPLOAD =================

@app.on_message(filters.document)
async def upload(_, message):
    uid = message.from_user.id
    user_dir = get_user_dir(uid)

    filename = message.document.file_name
    if not is_supported(filename):
        await message.reply_text("❌ Unsupported file")
        return

    path = os.path.join(user_dir, filename)
    await message.download(file_name=path)

    if filename.endswith(".zip"):
        with zipfile.ZipFile(path, "r") as z:
            z.extractall(user_dir)
        await message.reply_text("📦 ZIP Extracted")
        return

    await message.reply_text(f"✅ Saved send python {filename}")

# ================= TEXT HANDLER =================

@app.on_message(filters.text & ~filters.command("start"))
async def text_handler(_, message):
    uid = message.from_user.id
    user_dir = get_user_dir(uid)

    # -------- CREATE FLOW --------
    if uid in create_states:
        state = create_states[uid]

        if state["step"] == "filename":
            filename = message.text.strip()
            if not is_supported(filename):
                await message.reply_text("❌ Invalid file")
                return

            state["filename"] = filename
            state["step"] = "code"
            await message.reply_text("✍️ Code bhejo")
            return

        if state["step"] == "code":
            path = os.path.join(user_dir, state["filename"])
            with open(path, "w") as f:
                f.write(message.text)

            del create_states[uid]
            await message.reply_text(f"✅ Created send python {state['filename']}")
            return

    parts = message.text.split()
    if len(parts) < 2:
        return

    cmd, filename = parts[0], parts[1]
    path = os.path.join(user_dir, filename)

    if not os.path.exists(path):
        await message.reply_text("❌ File not found")
        return

    if cmd == "python" and filename.endswith(".py"):
        req = os.path.join(user_dir, "requirements.txt")
        if os.path.exists(req):
            install_requirements(user_dir)

        proc = subprocess.Popen(
            ["python", filename],
            cwd=user_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        user_processes.setdefault(uid, {})[filename] = proc
        await message.reply_text(f"🚀 {filename} started")

    elif cmd == "node" and filename.endswith(".js"):
        proc = subprocess.Popen(["node", filename], cwd=user_dir)
        user_processes.setdefault(uid, {})[filename] = proc
        await message.reply_text(f"🚀 {filename} started")

    elif cmd == "json" and filename.endswith(".json"):
        port = free_port()
        proc = subprocess.Popen(
            ["python", "-m", "http.server", str(port)],
            cwd=user_dir
        )
        user_processes.setdefault(uid, {})[filename] = proc
        await message.reply_text(f"http://localhost:{port}/{filename}")

# ================= RUN =================

print("🔥 Hosting Bot Running")
app.run()