import telebot
from telebot import types
import json, os
from openpyxl import Workbook, load_workbook
from datetime import datetime
from flask import Flask
from threading import Thread
import io
from openpyxl import Workbook

app = Flask(__name__)
@app.route('/')
def home():
    return "MAIL SHOP BD Bot is Live!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
Thread(target=run_web, daemon=True).start()

BOT_TOKEN = os.environ.get("8984459858:AAGvubYdnmIVYkg_0fulewhQPcUpoIu6KjY")
ADMIN_ID = 7952385899
ADMIN_USERNAME = "@ASAD_VAI_RT"
bot = telebot.TeleBot("8984459858:AAGvubYdnmIVYkg_0fulewhQPcUpoIu6KjY")
# তোমার পেমেন্ট নাম্বার
DEFAULT_PAYMENTS = {
    "bkash": "01613014899",
    "nagad": "01787923731"
}

def payment_name(key):
    key = key.lower()
    if key == "bkash":
        return "🩷 bKash"
    if key == "nagad":
        return "🧡 Nagad"
    if key == "rocket":
        return "💜 Rocket"
    return f"💳 {key.capitalize()}"

DEFAULT_DASH = """╔═════════════════════╗
║ 💎 MAIL SHOP BD 💎 ║
╚═════════════════════╝
👤 Name: {name}
💌 Username: {username}
🆔 ID: {uid}
💰 Balance: {bal:.2f} Tk

🛒 নিচ থেকে প্রোডাক্ট সিলেক্ট করে কিনো।"""

def save():
    json.dump(data, open("data.json","w"))

if not os.path.exists("data.json"):
    data = {"products": {}, "users": {}, "payments": DEFAULT_PAYMENTS.copy(), "channels": [], "temp": {}, "orders": {}, "deposits": {}, "settings": {"dashboard": DEFAULT_DASH, "banner": None}}
    json.dump(data, open("data.json","w"))
else:
    try:
        data = json.load(open("data.json"))
    except:
        data = {"products": {}, "users": {}, "payments": DEFAULT_PAYMENTS.copy(), "channels": [], "temp": {}, "orders": {}, "deposits": {}, "settings": {"dashboard": DEFAULT_DASH, "banner": None}}
        save()

if "settings" not in data:
    data["settings"] = {"dashboard": DEFAULT_DASH, "banner": None}
if "temp" not in data:
    data["temp"] = {}
if "orders" not in data:
    data["orders"] = {}
if "users" not in data:
    data["users"] = {}
if "products" not in data:
    data["products"] = {}
if "payments" not in data:
    data["payments"] = DEFAULT_PAYMENTS.copy()
if "channels" not in data:
    data["channels"] = []
if "deposits" not in data:
    data["deposits"] = {}
for k,v in DEFAULT_PAYMENTS.items():
    if k not in data["payments"]:
        data["payments"][k] = v
save()

def get_user(uid, msg=None):
    uid = str(uid)
    if uid not in data["users"]:
        name = msg.from_user.first_name if msg else ""
        username = msg.from_user.username or "" if msg else ""
        data["users"][uid] = {"balance": 0, "name": name, "username": username, "bought": [], "bought_count": 0}
        save()
    else:
        if msg:
            if msg.from_user.first_name:
                data["users"][uid]["name"] = msg.from_user.first_name
            if msg.from_user.username:
                data["users"][uid]["username"] = msg.from_user.username
            save()
    return data["users"][uid]

def is_header_row(row):
    txt = " ".join([str(v).lower() for v in row if v is not None])
    return "email" in txt and "pass" in txt

def count_stock(key):
    path = f"stock_{key}.xlsx"
    if not os.path.exists(path):
        return 0
    try:
        wb = load_workbook(path)
        ws = wb.active
        c = 0
        first = True
        for row in ws.iter_rows(values_only=True):
            if not any(v is not None and str(v).strip() != "" for v in row):
                continue
            if first and is_header_row(row):
                first = False
                continue
            first = False
            c += 1
        return c
    except:
        return 0

def get_stock_rows(key):
    path = f"stock_{key}.xlsx"
    if not os.path.exists(path):
        return None, []
    wb = load_workbook(path)
    ws = wb.active
    rows = []
    first = True
    header = None
    for row in ws.iter_rows(values_only=True):
        if not any(v is not None and str(v).strip() != "" for v in row):
            continue
        if first and is_header_row(row):
            header = list(row)
            first = False
            continue
        first = False
        rows.append(list(row))
    return header, rows

def check_join(uid):
    for ch in data["channels"]:
        try:
            m = bot.get_chat_member(ch, int(uid))
            if m.status in ["left", "kicked"]:
                return False
        except:
            return False
    return True

def join_markup():
    markup = types.InlineKeyboardMarkup()
    for ch in data["channels"]:
        markup.add(types.InlineKeyboardButton(f"Join {ch}", url=f"https://t.me/{ch.replace('@','')}"))
    markup.add(types.InlineKeyboardButton("Join করছি, Check করো", callback_data="check_join"))
    return markup

@bot.message_handler(commands=['start'])
def start(message):
    uid = str(message.from_user.id)
    if uid in data["temp"]:
        del data["temp"][uid]
        save()
    get_user(uid, message)
    if data["channels"] and not check_join(uid):
        bot.send_message(message.chat.id, "আগে চ্যানেলে জয়েন করো!", reply_markup=join_markup())
        return
    show_menu(message.chat.id, uid, message)

@bot.message_handler(commands=['cancel'])
def cancel_cmd(message):
    uid = str(message.from_user.id)
    if uid in data["temp"]:
        del data["temp"][uid]
        save()
        bot.send_message(message.chat.id, "❌ ক্যানসেল হইছে। /start দাও।")
    else:
        bot.send_message(message.chat.id, "ক্যানসেল করার মতো কিছু নাই। /start দাও।")

@bot.message_handler(commands=['myorders'])
def myorders(message):
    uid = str(message.from_user.id)
    u = get_user(uid, message)
    if not u.get("bought"):
        bot.send_message(message.chat.id, "তুমি এখনো কিছু কিনো নাই।")
        return
    txt = "🛒 তোমার অর্ডার:\n\n" + "\n".join([f"• {x}" for x in u["bought"]])
    txt += f"\n\nমোট কিনছো: {u['bought_count']} টা\nব্যালেন্স: {u['balance']} Tk"
    bot.send_message(message.chat.id, txt)

@bot.message_handler(commands=['help'])
def help_cmd(message):
    bot.send_message(message.chat.id, "কমান্ড:\n/start - মেনু\n/myorders - আমার কেনাকাটা\n/cancel - চলমান কাজ বাদ দাও")

def show_menu(chat_id, uid, message=None):
    u = get_user(uid, message)
    name = u.get("name") or (message.from_user.first_name if message else "User")
    username = f"@{u.get('username')}" if u.get("username") else "@NoUsername"
    bal = u["balance"]
    dash_template = data["settings"].get("dashboard") or DEFAULT_DASH
    try:
        text = dash_template.format(name=name, username=username, uid=uid, bal=bal)
    except:
        text = dash_template
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(f"💰 Balance: {bal:.2f} Tk", callback_data="mybal"))
    markup.add(types.InlineKeyboardButton("💳 ডিপোজিট ", callback_data="deposit"))
    markup.add(types.InlineKeyboardButton("🛒 আমার অর্ডার", callback_data="myorders_btn"))
    for key, p in data["products"].items():
        stock = count_stock(key)
        stock_emoji = "✅" if stock > 0 else "❌"
        markup.add(types.InlineKeyboardButton(f"💎 {p['name']} - {p['price']} Tk | {stock_emoji} স্টক: {stock}", callback_data=f"buy_{key}"))
    markup.add(types.InlineKeyboardButton("🚀 START SHOPPING NOW 🚀", callback_data="back_menu"))
    markup.add(types.InlineKeyboardButton(f"💬 Support - {ADMIN_USERNAME}", url=f"https://t.me/{ADMIN_USERNAME.replace('@','')}"))
    banner = data["settings"].get("banner")
    if banner and os.path.exists("banner.jpg"):
        try:
            with open("banner.jpg","rb") as f:
                bot.send_photo(chat_id, f, caption=text, reply_markup=markup)
            return
        except:
            pass
    bot.send_message(chat_id, text, reply_markup=markup)

# ================= DEPOSIT SYSTEM - NEW =================

@bot.callback_query_handler(func=lambda c: c.data=="deposit")
def deposit_start(call):
    bot.answer_callback_query(call.id)
    if not data["payments"]:
        bot.send_message(call.message.chat.id, "❌ এখনো কোনো পেমেন্ট মেথড Add করা হয় নাই। এডমিনের সাথে যোগাযোগ করো।")
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    for key, num in data["payments"].items():
        markup.add(types.InlineKeyboardButton(f"{payment_name(key)} - {num}", callback_data=f"dep_select_{key}"))
    markup.add(types.InlineKeyboardButton("❌ ক্যানসেল", callback_data="back_menu"))
    bot.send_message(call.message.chat.id, "💳 ডিপোজিট করো\n\nকোন মেথডে টাকা পাঠাবা সিলেক্ট করো:", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dep_select_"))
def deposit_select_method(call):
    bot.answer_callback_query(call.id)
    method = call.data.replace("dep_select_", "").lower()
    if method not in data["payments"]:
        bot.send_message(call.message.chat.id, "এই মেথডটা পাওয়া যায় নাই।")
        return
    uid = str(call.from_user.id)
    data["temp"][uid] = {"step": "dep_amount", "method": method}
    save()
    bot.send_message(call.message.chat.id, f"তুমি সিলেক্ট করছো: {payment_name(method)}\n\n💰 কত টাকা ডিপোজিট করবা? শুধু সংখ্যা লিখো।\nযেমন: 100\n\nক্যানসেল করতে /cancel")

@bot.message_handler(func=lambda m: str(m.from_user.id) in data["temp"] and data["temp"][str(m.from_user.id)].get("step")=="dep_amount")
def deposit_amount_step(message):
    uid = str(message.from_user.id)
    try:
        amt = int(message.text.strip())
        if amt <= 0:
            raise ValueError()
    except:
        bot.send_message(message.chat.id, "শুধু সংখ্যা লিখো। যেমন: 100")
        return
    method = data["temp"][uid]["method"]
    number = data["payments"].get(method, "")
    data["temp"][uid]["amount"] = amt
    data["temp"][uid]["step"] = "dep_txid"
    save()
    bot.send_message(message.chat.id, f"✅ Amount: {amt} Tk\n\n📱 এখন এই নাম্বারে টাকা পাঠাও:\n\n{payment_name(method)}\n`{number}`\n\nটাকা পাঠানো হয়ে গেলে তোমার Transaction ID / TrxID টা লিখে পাঠাও।\n\nক্যানসেল করতে /cancel", parse_mode="Markdown")

@bot.message_handler(func=lambda m: str(m.from_user.id) in data["temp"] and data["temp"][str(m.from_user.id)].get("step")=="dep_txid")
def deposit_txid_step(message):
    uid = str(message.from_user.id)
    txid = message.text.strip()
    if len(txid) < 4:
        bot.send_message(message.chat.id, "সঠিক TrxID দাও।")
        return
    data["temp"][uid]["txid"] = txid
    data["temp"][uid]["step"] = "dep_screenshot"
    save()
    bot.send_message(message.chat.id, f"✅ TrxID: {txid}\n\n🧾 এখন পেমেন্টের স্ক্রিনশটপাঠাও।\n\nক্যানসেল করতে /cancel")

@bot.callback_query_handler(func=lambda c: c.data.startswith("dep_approve_"))
def deposit_approve(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "তুমি এডমিন না!", show_alert=True)
        return
    dep_id = call.data.replace("dep_approve_", "")
    dep = data["deposits"].get(dep_id)
    if not dep:
        bot.answer_callback_query(call.id, "এই রিকোয়েস্ট পাওয়া যায় নাই।")
        return
    if dep["status"] != "pending":
        bot.answer_callback_query(call.id, f"এইটা আগেই {dep['status']} করা হইছে।")
        return
    uid = dep["user_id"]
    get_user(uid)
    data["users"][uid]["balance"] += int(dep["amount"])
    dep["status"] = "approved"
    save()
    bot.answer_callback_query(call.id, "Approve হইছে ✅")
    try:
        bot.edit_message_caption(f"✅ APPROVED - {dep['amount']} Tk\n\n👤 {dep['user_name']} ({uid})\n{payment_name(dep['method'])} | TrxID: {dep['txid']}", chat_id=call.message.chat.id, message_id=call.message.message_id)
    except:
        bot.send_message(call.message.chat.id, f"✅ Approve হইছে: {dep['amount']} Tk - {uid}")
    try:
        bot.send_message(int(uid), f"✅ তোমার ডিপোজিট Approve হইছে!\n\n💰 {dep['amount']} Tk তোমার ব্যালেন্সে যোগ হইছে।\nনতুন ব্যালেন্স: {data['users'][uid]['balance']} Tk")
    except:
        pass

@bot.callback_query_handler(func=lambda c: c.data.startswith("dep_reject_"))
def deposit_reject(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "তুমি এডমিন না!", show_alert=True)
        return
    dep_id = call.data.replace("dep_reject_", "")
    dep = data["deposits"].get(dep_id)
    if not dep:
        bot.answer_callback_query(call.id, "এই রিকোয়েস্ট পাওয়া যায় নাই।")
        return
    if dep["status"] != "pending":
        bot.answer_callback_query(call.id, f"এইটা আগেই {dep['status']} করা হইছে।")
        return
    dep["status"] = "rejected"
    save()
    bot.answer_callback_query(call.id, "Reject হইছে ❌")
    try:
        bot.edit_message_caption(f"❌ REJECTED - {dep['amount']} Tk\n\n👤 {dep['user_name']} ({dep['user_id']})\n{payment_name(dep['method'])} | TrxID: {dep['txid']}", chat_id=call.message.chat.id, message_id=call.message.message_id)
    except:
        bot.send_message(call.message.chat.id, f"❌ Reject হইছে: {dep['amount']} Tk")
    try:
        bot.send_message(int(dep["user_id"]), f"❌ তোমার ডিপোজিট Reject হইছে।\n\n💰 {dep['amount']} Tk\nTrxID: {dep['txid']}\n\nসঠিক তথ্য দিয়ে আবার চেষ্টা করো বা সাপোর্টে মেসেজ দাও।")
    except:
        pass

@bot.message_handler(commands=['deposit'])
def deposit_cmd(message):
    markup = types.InlineKeyboardMarkup(row_width=1)
    for key, num in data["payments"].items():
        markup.add(types.InlineKeyboardButton(f"{payment_name(key)} - {num}", callback_data=f"dep_select_{key}"))
    bot.send_message(message.chat.id, "💳 ডিপোজিট করো\n\nকোন মেথডে টাকা পাঠাবা সিলেক্ট করো:", reply_markup=markup)

# ================= DEPOSIT END =================

@bot.callback_query_handler(func=lambda c: c.data=="check_join")
def check_join_btn(call):
    uid = str(call.from_user.id)
    if check_join(uid):
        bot.answer_callback_query(call.id, "জয়েন হইছে!")
        bot.send_message(call.message.chat.id, "জয়েন হইছে!")
        show_menu(call.message.chat.id, uid, call)
    else:
        bot.answer_callback_query(call.id, "এখনো জয়েন করো নাই!", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data=="mybal")
def mybal(call):
    u = get_user(call.from_user.id)
    bot.answer_callback_query(call.id, f"তোমার ব্যালেন্স: {u['balance']} Tk", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data=="myorders_btn")
def myorders_btn(call):
    bot.answer_callback_query(call.id)
    uid = str(call.from_user.id)
    u = get_user(uid, call)
    if not u.get("bought"):
        bot.send_message(call.message.chat.id, "তুমি এখনো কিছু কিনো নাই।")
        return
    txt = "🛒 তোমার অর্ডার:\n\n" + "\n".join([f"• {x}" for x in u["bought"]])
    bot.send_message(call.message.chat.id, txt)

@bot.callback_query_handler(func=lambda c: c.data=="back_menu")
def back_menu(call):
    bot.answer_callback_query(call.id)
    show_menu(call.message.chat.id, str(call.from_user.id), call)

@bot.message_handler(commands=['admin'])
def admin(message):
    if message.from_user.id != ADMIN_ID:
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("✏️ ড্যাশবোর্ড মেসেজ চেঞ্জ", callback_data="admin_change_dash"))
    markup.add(types.InlineKeyboardButton("🖼️ ব্যানার চেঞ্জ", callback_data="admin_change_banner"))
    markup.add(types.InlineKeyboardButton("➕ প্রোডাক্ট Add", callback_data="admin_add_product"))
    markup.add(types.InlineKeyboardButton("🗑️ প্রোডাক্ট Delete", callback_data="admin_del_list"))
    markup.add(types.InlineKeyboardButton("📤 Excel Upload / স্টক Add", callback_data="admin_upload_list"))
    markup.add(types.InlineKeyboardButton("📢 সবাইকে মেসেজ (Broadcast)", callback_data="broadcast_start"))
    markup.add(types.InlineKeyboardButton("📊 Status", callback_data="status"))
    markup.add(types.InlineKeyboardButton("📥 Receive - Excel", callback_data="receive_excel"))
    markup.add(types.InlineKeyboardButton("📋 চ্যানেল লিস্ট", callback_data="channel_list"))
    bot.send_message(message.chat.id, f"👑 এডমিন প্যানেল\n\nপেমেন্ট: /addpayment bkash 016XXX\nচ্যানেল: /addchannel @mychannel\nব্যালেন্স দিতে: /addbalance আইডি টাকা\nব্যালেন্স কাটতে: /removebalance আইডি টাকা", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data=="channel_list")
def channel_list(call):
    if call.from_user.id != ADMIN_ID:
        return
    bot.answer_callback_query(call.id)
    if not data["channels"]:
        bot.send_message(call.message.chat.id, "কোনো চ্যানেল নাই।")
        return
    bot.send_message(call.message.chat.id, "চ্যানেল লিস্ট:\n" + "\n".join(data["channels"]) + "\n\nডিলিট করতে: /delchannel @name")

@bot.message_handler(commands=['addbalance'])
def addbalance(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, uid, amt = message.text.split()
        amt = int(amt)
        get_user(uid)
        data["users"][uid]["balance"] += amt
        save()
        bot.send_message(message.chat.id, f"✅ {uid} কে {amt} Tk দেওয়া হইছে। নতুন ব্যালেন্স: {data['users'][uid]['balance']} Tk")
        try:
            bot.send_message(int(uid), f"✅ এডমিন তোমাকে {amt} Tk দিছে। নতুন ব্যালেন্স: {data['users'][uid]['balance']} Tk")
        except:
            pass
    except:
        bot.send_message(message.chat.id, "ভুল! /addbalance আইডি টাকা")

@bot.message_handler(commands=['removebalance'])
def removebalance(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, uid, amt = message.text.split()
        amt = int(amt)
        get_user(uid)
        data["users"][uid]["balance"] -= amt
        save()
        bot.send_message(message.chat.id, f"✅ {uid} থেকে {amt} Tk কাটা হইছে।")
    except:
        bot.send_message(message.chat.id, "ভুল! /removebalance আইডি টাকা")

@bot.callback_query_handler(func=lambda c: c.data=="admin_change_dash")
def change_dash_start(call):
    if call.from_user.id != ADMIN_ID:
        return
    data["temp"][str(call.from_user.id)] = {"step": "change_dash"}
    save()
    bot.send_message(call.message.chat.id, "নতুন ড্যাশবোর্ড মেসেজ লিখে পাঠাও।\n{name} {username} {uid} {bal} ব্যবহার করতে পারবা।")

@bot.message_handler(func=lambda m: str(m.from_user.id) in data["temp"] and data["temp"][str(m.from_user.id)].get("step")=="change_dash")
def change_dash_save(message):
    if message.from_user.id != ADMIN_ID:
        return
    data["settings"]["dashboard"] = message.text
    del data["temp"][str(message.from_user.id)]
    save()
    bot.send_message(message.chat.id, "✅ ড্যাশবোর্ড চেঞ্জ হইছে!")

@bot.callback_query_handler(func=lambda c: c.data=="admin_change_banner")
def change_banner_start(call):
    if call.from_user.id != ADMIN_ID:
        return
    data["temp"][str(call.from_user.id)] = {"step": "change_banner"}
    save()
    bot.send_message(call.message.chat.id, "নতুন ব্যানার ছবিটা পাঠাও।")

@bot.message_handler(commands=['addchannel'])
def addch(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, ch = message.text.split()
        if ch not in data["channels"]:
            data["channels"].append(ch)
            save()
        bot.send_message(message.chat.id, f"চ্যানেল Add: {ch}")
    except:
        bot.send_message(message.chat.id, "ভুল! /addchannel @mychannel")

@bot.message_handler(commands=['delchannel'])
def delch(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, ch = message.text.split()
        data["channels"].remove(ch)
        save()
        bot.send_message(message.chat.id, "চ্যানেল Delete হইছে")
    except:
        bot.send_message(message.chat.id, "ভুল! /delchannel @mychannel")

@bot.message_handler(commands=['addpayment'])
def addpay(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, key, num = message.text.split()
        data["payments"][key.lower()] = num
        save()
        bot.send_message(message.chat.id, f"পেমেন্ট Add: {key} - {num}")
    except:
        bot.send_message(message.chat.id, "ভুল! /addpayment bkash 016XXX")

@bot.message_handler(commands=['delpayment'])
def delpay(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, key = message.text.split()
        del data["payments"][key.lower()]
        save()
        bot.send_message(message.chat.id, "ডিলিট হইছে")
    except:
        bot.send_message(message.chat.id, "ভুল! /delpayment bkash")

@bot.callback_query_handler(func=lambda c: c.data=="admin_add_product")
def admin_add_start(call):
    if call.from_user.id != ADMIN_ID:
        return
    data["temp"][str(call.from_user.id)] = {"step": "prod_name"}
    save()
    bot.send_message(call.message.chat.id, "প্রোডাক্টের নাম কি? ক্যানসেল করতে /cancel")

@bot.message_handler(func=lambda m: str(m.from_user.id) in data["temp"] and data["temp"][str(m.from_user.id)].get("step")=="prod_name")
def prod_name_step(message):
    if message.from_user.id != ADMIN_ID:
        return
    uid = str(message.from_user.id)
    data["temp"][uid]["prod_name"] = message.text.strip()
    data["temp"][uid]["step"] = "prod_price"
    save()
    bot.send_message(message.chat.id, f"নাম: {message.text}\n\nএখন দাম কত? যেমন: 50")

@bot.message_handler(func=lambda m: str(m.from_user.id) in data["temp"] and data["temp"][str(m.from_user.id)].get("step")=="prod_price")
def prod_price_step(message):
    if message.from_user.id != ADMIN_ID:
        return
    uid = str(message.from_user.id)
    try:
        price = float(message.text.strip())
    except:
        bot.send_message(message.chat.id, "শুধু সংখ্যা লিখো। যেমন: 50")
        return
    data["temp"][uid]["prod_price"] = price
    data["temp"][uid]["step"] = "prod_excel"
    save()
    bot.send_message(message.chat.id, f"দাম: {price} Tk / পিস\n\nএখন Excel ফাইলটা পাঠাও।")

@bot.callback_query_handler(func=lambda c: c.data=="admin_upload_list")
def upload_list(call):
    if call.from_user.id != ADMIN_ID:
        return
    if not data["products"]:
        bot.send_message(call.message.chat.id, "কোনো প্রোডাক্ট নাই।")
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    for key, p in data["products"].items():
        markup.add(types.InlineKeyboardButton(f"{p['name']} - স্টক Add করো", callback_data=f"upload_for_{key}"))
    bot.send_message(call.message.chat.id, "কোন প্রোডাক্টে স্টক Add করবা?", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("upload_for_"))
def upload_for(call):
    if call.from_user.id != ADMIN_ID:
        return
    key = call.data.replace("upload_for_", "")
    p = data["products"].get(key)
    if not p:
        return
    data["temp"][str(call.from_user.id)] = {"step": "prod_excel_old", "key": key}
    save()
    bot.send_message(call.message.chat.id, f"{p['name']} এর জন্য এখন Excel ফাইলটা পাঠাও।")

@bot.callback_query_handler(func=lambda c: c.data=="admin_del_list")
def del_list(call):
    if call.from_user.id != ADMIN_ID:
        return
    if not data["products"]:
        bot.send_message(call.message.chat.id, "কোনো প্রোডাক্ট নাই।")
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    for key, p in data["products"].items():
        markup.add(types.InlineKeyboardButton(f"{p['name']} Delete", callback_data=f"delprod_{key}"))
    bot.send_message(call.message.chat.id, "কোনটা Delete করবা?", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("delprod_"))
def delprod_btn(call):
    if call.from_user.id != ADMIN_ID:
        return
    key = call.data.replace("delprod_", "")
    if key in data["products"]:
        del data["products"][key]
        save()
        path = f"stock_{key}.xlsx"
        if os.path.exists(path):
            os.remove(path)
        bot.send_message(call.message.chat.id, "প্রোডাক্ট Delete হইছে")

@bot.message_handler(content_types=['document'])
def handle_doc(message):
    uid = str(message.from_user.id)
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "এইখানে ফাইল পাঠানো যাবে না।")
        return
    if uid not in data["temp"]:
        return
    t = data["temp"][uid]
    if t.get("step") not in ["prod_excel", "prod_excel_old"]:
        return
    try:
        file_info = bot.get_file(message.document.file_id)
        downloaded = bot.download_file(file_info.file_path)
    except Exception as e:
        bot.send_message(message.chat.id, f"ফাইল ডাউনলোড হয় নাই: {e}")
        return
    if t["step"] == "prod_excel":
        key = f"p{len(data['products'])+1}_{int(datetime.now().timestamp())}"
        path = f"stock_{key}.xlsx"
        with open(path, "wb") as f:
            f.write(downloaded)
        data["products"][key] = {"name": t["prod_name"], "price": t["prod_price"]}
        del data["temp"][uid]
        save()
        stock = count_stock(key)
        bot.send_message(message.chat.id, f"✅ প্রোডাক্ট Add হইছে!\nনাম: {t['prod_name']}\nদাম: {t['prod_price']} Tk\nস্টক: {stock} পিস")
    else:
        key = t["key"]
        path = f"stock_{key}.xlsx"
        header_old, old_rows = get_stock_rows(key) if os.path.exists(path) else (None, [])
        tmp_path = f"tmp_{uid}.xlsx"
        with open(tmp_path, "wb") as f:
            f.write(downloaded)
        try:
            wb_new = load_workbook(tmp_path)
            ws_new = wb_new.active
            new_rows_raw = list(ws_new.iter_rows(values_only=True))
        except:
            new_rows_raw = []
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        new_rows = []
        first = True
        for r in new_rows_raw:
            if not any(v is not None and str(v).strip() != "" for v in r):
                continue
            if first and is_header_row(r):
                first = False
                continue
            first = False
            new_rows.append(list(r))
        wb = Workbook()
        ws = wb.active
        if header_old:
            ws.append(header_old)
        for r in old_rows:
            ws.append(r)
        for r in new_rows:
            ws.append(r)
        wb.save(path)
        del data["temp"][uid]
        save()
        stock = count_stock(key)
        bot.send_message(message.chat.id, f"✅ স্টক Add হইছে!\nনতুন: {len(new_rows)} পিস\nমোট স্টক: {stock} পিস")

@bot.callback_query_handler(func=lambda c: c.data=="status")
def status(call):
    if call.from_user.id != ADMIN_ID:
        return
    bot.answer_callback_query(call.id)
    total_users = len(data["users"])
    total_bal = sum([u.get("balance", 0) for u in data["users"].values()])
    total_products = len(data["products"])
    pending = len([d for d in data["deposits"].values() if d["status"]=="pending"])
    bot.send_message(call.message.chat.id, f"📊 স্ট্যাটাস\n\n👥 মোট ইউজার: {total_users}\n💰 মোট ব্যালেন্স: {total_bal} Tk\n📦 প্রোডাক্ট: {total_products} টা\n⏳ পেন্ডিং ডিপোজিট: {pending} টা")

@bot.callback_query_handler(func=lambda c: c.data=="broadcast_start")
def broadcast_start(call):
    if call.from_user.id != ADMIN_ID:
        return
    data["temp"][str(call.from_user.id)] = {"step": "broadcast"}
    save()
    bot.send_message(call.message.chat.id, "সবাইকে কি মেসেজ পাঠাবা? লিখে পাঠাও।")

@bot.message_handler(func=lambda m: str(m.from_user.id) in data["temp"] and data["temp"][str(m.from_user.id)].get("step")=="broadcast")
def broadcast_send(message):
    if message.from_user.id != ADMIN_ID:
        return
    del data["temp"][str(message.from_user.id)]
    save()
    sent = 0
    for uid in list(data["users"].keys()):
        try:
            bot.send_message(int(uid), message.text)
            sent += 1
        except:
            pass
    bot.send_message(message.chat.id, f"✅ {sent} জনকে পাঠানো হইছে।")

@bot.callback_query_handler(func=lambda c: c.data=="receive_excel")
def receive_excel(call):
    if call.from_user.id != ADMIN_ID:
        return
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "Excel নিতে চাইলে প্রোডাক্টের স্টক ফাইল Railway থেকে ডাউনলোড করতে হবে।")

@bot.callback_query_handler(func=lambda c: c.data.startswith("buy_"))
def buy_product(call):
    bot.answer_callback_query(call.id)
    key = call.data.replace("buy_", "", 1)
    p = data["products"].get(key)
    if not p:
        bot.send_message(call.message.chat.id, "প্রোডাক্ট পাওয়া যায় নাই")
        return
    stock = count_stock(key)
    price = float(p["price"])
    def fmt(x):
        return ('%.2f' % x).rstrip('0').rstrip('.')
    markup = types.InlineKeyboardMarkup(row_width=2)
    for q in [1, 5, 10, 20, 50]:
        markup.add(types.InlineKeyboardButton(f"{q} পিস - {fmt(price*q)} Tk", callback_data=f"qty_{key}_{q}"))
    markup.add(types.InlineKeyboardButton("🔙 ফিরে যান", callback_data="back_menu"))
    bot.edit_message_text(
        f"📦 {p['name']}\n💰 দাম: {fmt(price)} Tk / পিস\n📦 স্টক: {stock} পিস\n\nকত পিস নিবেন?",
        call.message.chat.id, call.message.message_id, reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data.startswith("qty_"))
def buy_qty(call):
    bot.answer_callback_query(call.id, text="প্রসেস হচ্ছে...")
    try:
        # শেষের _ এর পরেরটা qty, বাকিটা key - key তে _ থাকলেও ভাঙবে না
        rest = call.data.replace("qty_", "", 1)
        key, qty_str = rest.rsplit("_", 1)
        qty = int(qty_str)
    except Exception as e:
        bot.send_message(call.message.chat.id, f"ভুল হয়েছে: {e}")
        return
    p = data["products"].get(key)
    if not p:
        bot.send_message(call.message.chat.id, "প্রোডাক্ট পাওয়া যায় নাই")
        return
    uid = str(call.from_user.id)
    bal = float(data["users"].get(uid, {}).get("balance", 0))
    price = float(p["price"])
    total = price * qty
    stock = count_stock(key)
    def fmt(x):
        return ('%.2f' % x).rstrip('0').rstrip('.')
    if stock < qty:
        bot.send_message(call.message.chat.id, f"❌ স্টক কম আছে! আছে মাত্র {stock} পিস")
        return
    if bal < total:
        bot.send_message(call.message.chat.id, f"❌ ব্যালেন্স কম! লাগবে {fmt(total)} Tk, আছে {fmt(bal)} Tk")
        return
    data["users"][uid]["balance"] = bal - total
    save()
    header, rows = get_stock_rows(key)
    items = []
    for _ in range(qty):
        it = get_stock_item(key)
        if it:
            items.append(it)
    text = f"✅ কেনা সম্পন্ন!\n📦 {p['name']} - {qty} পিস\n💰 মোট: {fmt(total)} Tk\n💳 বাকি ব্যালেন্স: {fmt(data['users'][uid]['balance'])} Tk\n\n--- আপনার কপি ---\n"
    for it in items:
        text += "\n" + " | ".join([str(x) for x in it])
    bot.send_message(call.message.chat.id, text)
    try:
        import io
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Copies"
        ws.append(header if header else ["Copy"])
        for it in items:
            ws.append(it)
        bio = io.BytesIO()
        wb.save(bio)
        bio.seek(0)
        bio.name = f"{p['name']}_{qty}pcs.xlsx"
        bot.send_document(call.message.chat.id, bio, caption=f"📄 {p['name']} - {qty} পিসের এক্সেল ফাইল")
    except Exception as e:
        bot.send_message(call.message.chat.id, f"এক্সেল বানাতে সমস্যা: {e}")
        bot.send_message(call.message.chat.id, f"এক্সেল বানাতে সমস্যা: {e}")
# একটাই ফটো হ্যান্ডলার - ডিপোজিট স্ক্রিনশট + ব্যানার দুইটাই এখানে
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    uid = str(message.from_user.id)
    if uid not in data["temp"]:
        return
    step = data["temp"][uid].get("step")
    # 1. ডিপোজিট স্ক্রিনশট
    if step == "dep_screenshot":
        t = data["temp"][uid]
        photo_id = message.photo[-1].file_id
        dep_id = f"dep_{uid}_{int(datetime.now().timestamp())}"
        data["deposits"][dep_id] = {
            "user_id": uid,
            "user_name": message.from_user.first_name or "",
            "username": message.from_user.username or "",
            "method": t["method"],
            "amount": t["amount"],
            "txid": t["txid"],
            "photo": photo_id,
            "status": "pending",
            "time": datetime.now().strftime("%d/%m %H:%M")
        }
        del data["temp"][uid]
        save()
        bot.send_message(message.chat.id, "✅ ডিপোজিট রিকোয়েস্ট পাঠানো হইছে!\n\nএডমিন চেক করে Approve করলে তোমার ব্যালেন্সে টাকা যোগ হয়ে যাবে। একটু অপেক্ষা করো।")
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("✅ Approve", callback_data=f"dep_approve_{dep_id}"),
            types.InlineKeyboardButton("❌ Reject", callback_data=f"dep_reject_{dep_id}")
        )
        caption = f"🔔 নতুন ডিপোজিট রিকোয়েস্ট!\n\n👤 Name: {message.from_user.first_name}\n🆔 ID: {uid}\n💌 Username: @{message.from_user.username or 'NoUsername'}\n\n{payment_name(t['method'])}\n💰 Amount: {t['amount']} Tk\n🧾 TrxID: {t['txid']}\n🕒 Time: {data['deposits'][dep_id]['time']}"
        try:
            bot.send_photo(ADMIN_ID, photo_id, caption=caption, reply_markup=markup)
        except Exception as e:
            bot.send_message(ADMIN_ID, caption + f"\n\n(ছবি পাঠানো যায় নাই: {e})", reply_markup=markup)
        return
    # 2. ব্যানার চেঞ্জ
    if step == "change_banner":
        if message.from_user.id != ADMIN_ID:
            return
        try:
            file_info = bot.get_file(message.photo[-1].file_id)
            downloaded = bot.download_file(file_info.file_path)
            with open("banner.jpg", "wb") as f:
                f.write(downloaded)
            data["settings"]["banner"] = True
            del data["temp"][uid]
            save()
            bot.send_message(message.chat.id, "✅ ব্যানার চেঞ্জ হইছে!")
        except Exception as e:
            bot.send_message(message.chat.id, f"ব্যানার সেভ হয় নাই: {e}")
        return

@bot.message_handler(func=lambda m: True)
def fallback(message):
    if str(message.from_user.id) in data["temp"]:
        return
    if message.text and message.text.startswith("/"):
        return
    bot.send_message(message.chat.id, "মেনু দেখতে /start দাও।")

print("Bot Starting...")
import time
while True:
    try:
        bot.infinity_polling(timeout=60, long_polling_timeout=60)
    except Exception as e:
        print(f"Bot crashed, restarting in 5 sec: {e}")
        time.sleep(5)
