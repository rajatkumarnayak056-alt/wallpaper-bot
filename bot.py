#!/usr/bin/env python3
"""Wallpaper bot - free unlimited 3D-depth wallpapers, all phone-brand styles, via Telegram."""
import os, io, json, random, threading, traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests
import wallpaper_gen as G

API = "https://api.telegram.org/bot{token}/{method}"
TOKEN = os.environ.get("BOT_TOKEN", "")
PORT = int(os.environ.get("PORT", "10000"))

STYLE_ORDER = ["nothing", "iphone", "pixel", "samsung", "oneplus", "xiaomi", "glass"]
CATS = ["animals", "cars", "text", "abstract"]
CAT_LABEL = {"animals": "Animals", "cars": "Cars", "text": "Typography", "abstract": "Abstract 3D"}
HD = {"w": 1440, "h": 3200}
SD = {"w": 1080, "h": 2340}
# per-chat state: {"style": key or "any", "cat": key or "any", "hd": bool}
STATE = {}

def api(method, **data):
    return requests.post(API.format(token=TOKEN, method=method), json=data, timeout=60)

def api_send_photo(chat_id, photo_bytes, caption, filename="wallpaper.jpg"):
    files = {"photo": (filename, photo_bytes, "image/jpeg")}
    return requests.post(API.format(token=TOKEN, method="sendPhoto"),
                         data={"chat_id": chat_id, "caption": caption[:1000]}, files=files, timeout=180)

def api_send_doc(chat_id, doc_bytes, caption, filename="wallpaper_fullres.jpg"):
    files = {"document": (filename, doc_bytes, "image/jpeg")}
    return requests.post(API.format(token=TOKEN, method="sendDocument"),
                         data={"chat_id": chat_id, "caption": caption[:1000]}, files=files, timeout=180)

def main_menu(chat_id):
    st = STATE.get(chat_id, {})
    style = st.get("style", "any"); cat = st.get("cat", "any")
    txt = ("🎨 *Wallpaper Studio*\n"
           "Unlimited free 3D-depth wallpapers in your phone's brand style.\n"
           f"Brand: *{G.STYLES[style]['name'] if style != 'any' else 'Surprise me'}*\n"
           f"Category: *{CAT_LABEL.get(cat, 'Surprise me')}*\n"
           f"Quality: *{'HD 1440x3200' if st.get('hd') else 'Full HD+ 1080x2340'}*\n\n"
           "Pick a brand, pick a category, then Generate. Every wallpaper is unique.")
    rows = []
    labels = {"nothing": "Nothing", "iphone": "iPhone", "pixel": "Pixel", "samsung": "Samsung",
              "oneplus": "OnePlus", "xiaomi": "Xiaomi", "glass": "Glass dark"}
    for i in range(0, len(STYLE_ORDER), 3):
        rows.append([{"text": ("✓ " if STYLE_ORDER[i + j] == style else "") + labels[STYLE_ORDER[i + j]],
                      "callback_data": "st:" + STYLE_ORDER[i + j]} for j in range(3) if i + j < len(STYLE_ORDER)])
    rows.append([{"text": "🎲 Surprise brand", "callback_data": "st:any"}])
    cl = [("🐕 Animals", "cat:animals"), ("🚗 Cars", "cat:cars"), ("✍️ Typography", "cat:text"),
          ("🌈 Abstract 3D", "cat:abstract"), ("🎲 Surprise", "cat:any")]
    for i in range(0, len(cl), 3):
        row = []
        for j in range(3):
            if i + j < len(cl):
                lab, cb = cl[i + j]
                row.append({"text": lab, "callback_data": cb})
        rows.append(row)
    rows.append([{"text": "✨ GENERATE WALLPAPER", "callback_data": "go"}])
    rows.append([{"text": ("⭐ HD 1440x3200" if not st.get("hd") else "🔁 Back to 1080x2340"),
                  "callback_data": "hd"}])
    return txt, {"inline_keyboard": rows}

def send_menu(chat_id, mid=None):
    txt, kb = main_menu(chat_id)
    data = {"chat_id": chat_id, "text": txt, "reply_markup": kb, "parse_mode": "Markdown"}
    api("editMessageText" if mid else "sendMessage", message_id=mid, **data) if mid else api("sendMessage", **data)

def gen_and_send(chat_id):
    st = STATE.get(chat_id, {})
    style = st.get("style", "any"); cat = st.get("cat", "any")
    if style == "any": style = random.choice(STYLE_ORDER)
    if cat == "any": cat = random.choice(CATS)
    seed = random.randrange(10 ** 6)
    dims = HD if st.get("hd") else SD
    st.setdefault("style", style); st.setdefault("cat", cat)
    try:
        api("sendChatAction", chat_id=chat_id, action="upload_photo")
        img = G.generate(style, cat, seed, dims["w"], dims["h"])
        buf = io.BytesIO(); img.save(buf, "JPEG", quality=90); buf.seek(0)
        cap = (f"{G.STYLES[style]['name']} · {CAT_LABEL[cat]} · #{seed}\n"
               f"{dims['w']}x{dims['h']}")
        r = api_send_photo(chat_id, buf.getvalue(), cap)
        if r.ok:
            STATE[chat_id] = dict(st, last=(style, cat, seed))
            send_menu(chat_id)
            return
        # sendPhoto can reject huge ones; fall back to document
        buf.seek(0)
        api_send_doc(chat_id, buf.getvalue(), cap)
        STATE[chat_id] = dict(st, last=(style, cat, seed))
        send_menu(chat_id)
    except Exception:
        traceback.print_exc()
        api("sendMessage", chat_id=chat_id, text="⚠️ Generation hiccup, tap Generate again.")

def resend_full(chat_id):
    st = STATE.get(chat_id, {})
    last = st.get("last")
    if not last:
        api("sendMessage", chat_id=chat_id, text="Generate a wallpaper first 🙂")
        return
    style, cat, seed = last
    dims = HD if st.get("hd") else SD
    try:
        img = G.generate(style, cat, seed, dims["w"], dims["h"])
        buf = io.BytesIO(); img.save(buf, "JPEG", quality=95); buf.seek(0)
        api_send_doc(chat_id, buf.getvalue(), f"Full-res {dims['w']}x{dims['h']} · #{seed}")
    except Exception:
        traceback.print_exc()
        api("sendMessage", chat_id=chat_id, text="⚠️ Couldn't resend, try Generate again.")

def handle_update(u):
    if "message" in u:
        m = u["message"]; chat_id = m["chat"]["id"]
        if "text" in m and m["text"].startswith("/start"):
            STATE[chat_id] = STATE.get(chat_id, {})
            send_menu(chat_id)
    elif "callback_query" in u:
        q = u["callback_query"]
        chat_id = q["message"]["chat"]["id"]; mid = q["message"]["message_id"]
        data = q.get("data", "")
        st = STATE.setdefault(chat_id, {})
        if data.startswith("st:"): st["style"] = data[3:]
        elif data.startswith("cat:"): st["cat"] = data[4:]
        elif data == "hd": st["hd"] = not st.get("hd")
        elif data == "go":
            api("answerCallbackQuery", callback_query_id=q["id"])
            gen_and_send(chat_id); return
        api("answerCallbackQuery", callback_query_id=q["id"])
        send_menu(chat_id, mid=mid)

def poll():
    offset = 0
    while True:
        try:
            r = requests.get(API.format(token=TOKEN, method="getUpdates"),
                             params={"offset": offset, "timeout": 25}, timeout=40)
            for u in r.json().get("result", []):
                offset = u["update_id"] + 1
                try: handle_update(u)
                except Exception: traceback.print_exc()
        except Exception:
            traceback.print_exc()
            import time; time.sleep(3)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"wallpaper bot alive")
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=lambda: HTTPServer(("0.0.0.0", PORT), H).serve_forever(), daemon=True).start()
    print("wallpaper bot starting")
    try:
        me = api("getMe").json()
        if me.get("ok"):
            print("TOKEN OK, bot username: @" + me["result"]["username"])
        else:
            print("TOKEN INVALID:", json.dumps(me)[:200])
    except Exception:
        traceback.print_exc()
    # keep-alive: ping own URL every 9 min so the Render free instance never spins down
    _base = os.environ.get("RENDER_EXTERNAL_URL") or "https://wallpaper-bot-gyqc.onrender.com"
    def _ping():
        import time as _t
        while True:
            try:
                requests.get(_base + "/", timeout=15)
            except Exception:
                pass
            _t.sleep(540)
    threading.Thread(target=_ping, daemon=True).start()
    poll()
