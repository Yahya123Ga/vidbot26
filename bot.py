import os
import json
import time
import subprocess
import telebot
from telebot import types
import yt_dlp

# ⚠️ ضع التوكن الخاص بك من BotFather بين علامات التنصيص بالأسفل
BOT_TOKEN = "ضع_التوكن_هنا"
bot = telebot.TeleBot(BOT_TOKEN)

# معرف الأدمن الخاص بك (يحيى) جاهز ومفعل
ADMIN_ID = 8901323626

STATE_FILE = 'bot_state.json'
STATE_PUSH_INTERVAL = 300  # ثواني: أقل مدة بين كل حفظ للعدادات

last_state_push = [0.0]


def load_state():
    try:
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state():
    data = {
        'vip_users': sorted(vip_users),
        'users': {},
    }
    for uid, info in user_data.items():
        data['users'][str(uid)] = {
            'lang': info.get('lang', 'ar'),
            'downloads': info.get('downloads', 0),
        }
    try:
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except Exception as e:
        print(f"State write error: {e}")
        return False
    return True


def push_state(message):
    if not save_state():
        return
    try:
        subprocess.run(['git', 'add', STATE_FILE], check=False)
        subprocess.run(['git', '-c', 'user.name=vidbot26', '-c', 'user.email=vidbot26@users.noreply.github.com',
                        'commit', '-m', message], check=False)
        subprocess.run(['git', 'push'], check=False)
        last_state_push[0] = time.time()
    except Exception as e:
        print(f"Persist error: {e}")


def push_state_throttled():
    if time.time() - last_state_push[0] >= STATE_PUSH_INTERVAL:
        push_state('Update bot state')


_state = load_state()

user_data = {}
for _uid, _info in (_state.get('users') or {}).items():
    try:
        user_data[int(_uid)] = {
            'lang': _info.get('lang', 'ar'),
            'downloads': int(_info.get('downloads', 0)),
            'current_link': '',
        }
    except Exception:
        pass

vip_users = set()
for _uid in (_state.get('vip_users') or []):
    try:
        vip_users.add(int(_uid))
    except Exception:
        pass

# صاحب البوت دايماً VIP — بدون أي حد للتحميل
if ADMIN_ID not in vip_users:
    vip_users.add(ADMIN_ID)
    push_state('Ensure admin VIP')


# حد أقصى لحجم الفيديو اللي تليجرام يقدر يستقبله (٥٠ ميجا)
MAX_VIDEO_SIZE = 50 * 1024 * 1024

SIZE_WARNING = {
    "ar": "⚠️ الفيديو ده حجمه أكبر من ٥٠ ميجا، فمش هينفع يتبعت على تليجرام.",
    "en": "⚠️ This video is larger than 50 MB, so Telegram can't accept it.",
    "fa": "⚠️ حجم این ویدیو بیشتر از ۵۰ مگابایت است، بنابراین تلگرام نمی‌تواند آن را ارسال کند.",
}

SIZE_BUTTONS = {
    "ar": ("لا أريد", "تنزيل بصيغة MP3"),
    "en": ("No thanks", "Send MP3"),
    "fa": ("نه، نمی‌خواهم", "ارسال MP3"),
}

SIZE_CALLBACK_NO = "size_no"
SIZE_CALLBACK_MP3 = "size_mp3"

def get_welcome_text(lang, user_id):
    account_type = "عضو مميز VIP ✨ (تحميل غير محدود)" if user_id in vip_users else "حساب مجاني 🎁 (3 تحميلات يومياً)"
    if lang == "en":
        account_type_en = "VIP Member ✨ (Unlimited)" if user_id in vip_users else "Free Account 🎁 (3 Daily Downloads)"
        return (
            f"🚀 **Welcome to the ultimate Media Downloader Bot!**\n\n"
            f"🆔 **Your ID:** `{user_id}`\n"
            f"👑 **Account Status:** {account_type_en}\n\n"
            f"🎬 **Supported Platforms:**\n"
            f"• Facebook (Videos & Reels)\n"
            f"• Instagram (Reels & Posts)\n"
            f"• YouTube (Shorts)\n"
            f"• TikTok (Without Watermark)\n\n"
            f"🎵 **Audio Feature:** Extract high-quality MP3 from any video!"
        )
    else:
        return (
            f"🚀 **أهلاً بك في بوت التحميل الذكي المتكامل!**\n\n"
            f"🆔 **الـ ID الخاص بك:** `{user_id}`\n"
            f"👑 **نوع الحساب:** {account_type}\n\n"
            f"🎬 **البوت يدعم تحميل الفيديوهات من:**\n"
            f"• فيسبوك (Facebook Videos & Reels)\n"
            f"• إنستغرام (Instagram Reels)\n"
            f"• يوتيوب شورتس (YouTube Shorts)\n"
            f"• تيك توك (TikTok)\n\n"
            f"🎵 ويصنع أيضاً ميزة استخراج الصوت (MP3) لأي فيديو!"
        )

def get_language_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=False)
    markup.row(types.KeyboardButton("العربية 🇸🇦"), types.KeyboardButton("English 🇺🇸"))
    return markup

def get_download_keyboard(lang):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    if lang == "en":
        markup.row(types.KeyboardButton("🎬 Download Video"), types.KeyboardButton("🎵 Download Audio MP3"))
    else:
        markup.row(types.KeyboardButton("🎬 تحميل كفيديو"), types.KeyboardButton("🎵 تحميل كصوت MP3"))
    return markup

@bot.message_handler(commands=['users'])
def count_users(message):
    if message.from_user.id == ADMIN_ID:
        if not user_data:
            bot.reply_to(message, "📊 لا يوجد مستخدمين مسجلين في البوت حتى الآن.")
            return
            
        report = "📊 **تقرير مستخدمين البوت المفصل:**\n\n"
        for idx, u_id in enumerate(user_data.keys(), 1):
            status = "VIP ✨" if u_id in vip_users else "عادي 👤"
            report += f"{idx}. 🆔 `{u_id}` 👤 الحالة: **{status}**\n"
            
        report += f"\n📈 إجمالي عدد المشتركين: {len(user_data)}"
        bot.reply_to(message, report, parse_mode="Markdown")
    else:
        bot.reply_to(message, "⚠️ هذا الأمر خاص بمطور البوت فقط!")

@bot.message_handler(commands=['vip'])
def add_vip(message):
    if message.from_user.id == ADMIN_ID:
        try:
            args = message.text.split()
            if len(args) > 1:
                target_id = int(args[1])
                vip_users.add(target_id)
                push_state('Add VIP user')
                
                bot.reply_to(message, f"✅ تم تفعيل العضوية المميزة الـ VIP بنجاح للايدي: `{target_id}`", parse_mode="Markdown")
                
                try:
                    notification_msg = (
                        "🎉 **تهانينا! لقد تم ترقية حسابك إلى النسخة المميزة VIP بنجاح!**\n\n"
                        "🚀 يمكنك الآن التحميل من جميع المنصات بدون أي حدود يومية وبأعلى سرعة ممكنة. استمتع! 🔥"
                    )
                    bot.send_message(target_id, notification_msg, parse_mode="Markdown")
                except Exception:
                    pass
            else:
                bot.reply_to(message, "❌ يرجى كتابة الايدي بعد الأمر، مثال:\n`/vip 123456789`", parse_mode="Markdown")
        except ValueError:
            bot.reply_to(message, "❌ يرجى كتابة ايدي صحيح (أرقام فقط).")
    else:
        bot.reply_to(message, "⚠️ هذا الأمر خاص بمطور البوت فقط!")

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    if user_id not in user_data:
        user_data[user_id] = {"lang": "ar", "downloads": 0, "current_link": ""}
        push_state('Register new user')
    lang = user_data[user_id]["lang"]
    bot.send_message(message.chat.id, get_welcome_text(lang, user_id), parse_mode="Markdown", reply_markup=get_language_keyboard())

@bot.message_handler(func=lambda message: message.text in ["العربية 🇸🇦", "English 🇺🇸"])
def change_language(message):
    user_id = message.from_user.id
    if user_id not in user_data:
        user_data[user_id] = {"downloads": 0, "current_link": ""}
    user_data[user_id]["lang"] = "en" if message.text == "English 🇺🇸" else "ar"
    msg = "Language changed! 🇺🇸" if user_data[user_id]["lang"] == "en" else "تم تغيير اللغة! 🇸🇦"
    bot.send_message(message.chat.id, msg, reply_markup=get_language_keyboard())
    bot.send_message(message.chat.id, get_welcome_text(user_data[user_id]["lang"], user_id), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text.startswith("http://") or message.text.startswith("https://"))
def handle_links(message):
    user_id = message.from_user.id
    if user_id not in user_data:
        user_data[user_id] = {"lang": "ar", "downloads": 0, "current_link": ""}
    lang = user_data[user_id]["lang"]
    if user_id not in vip_users and user_data[user_id]["downloads"] >= 3:
        msg = "⚠️ You have reached your daily limit!" if lang == "en" else "⚠️ لقد استهلكت حدك المجاني اليومي (3 تحميلات)!"
        bot.reply_to(message, msg, reply_markup=get_language_keyboard())
        return
    user_data[user_id]["current_link"] = message.text
    msg = "⚡ Choose download type from the keyboard below:" if lang == "en" else "⚡ اختر نوع التحميل من الكيبورد بالأسفل:"
    bot.reply_to(message, msg, reply_markup=get_download_keyboard(lang))

@bot.message_handler(func=lambda message: message.text in ["🎬 تحميل كفيديو", "🎵 تحميل كصوت MP3", "🎬 Download Video", "🎵 Download Audio MP3"])
def process_keyboard_download(message):
    user_id = message.from_user.id
    if user_id not in user_data or not user_data[user_id]["current_link"]:
        bot.reply_to(message, "❌ أرسل رابطاً أولاً من فضلك.", reply_markup=get_language_keyboard())
        return
    lang = user_data[user_id]["lang"]
    link = user_data[user_id]["current_link"]
    choice = message.text
    is_audio = "صوت" in choice or "Audio" in choice
    status_msg = "🎬 Downloading video... please wait." if not is_audio else "🎵 Extracting MP3... please wait."
    if lang == "ar":
        status_msg = "🎬 جاري تحميل الفيديو... انتظر قليلاً." if not is_audio else "🎵 جاري استخراج صوت MP3... انتظر قليلاً."
    loading_msg = bot.send_message(message.chat.id, status_msg, reply_markup=types.ReplyKeyboardRemove())
    ydl_opts = {
        'outtmpl': f'downloads/{user_id}_%(id)s.%(ext)s',
        'merge_output_format': 'mp4',
        'quiet': True,
        'no_warnings': True
    }
    cookie_file = os.environ.get('YT_COOKIES_FILE')
    if cookie_file and os.path.exists(cookie_file):
        ydl_opts['cookiefile'] = cookie_file
    ydl_opts['extractor_args'] = {'youtube': {'player_client': ['tv', 'android_vr', 'web_safari']}}
    if is_audio:
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })
    else:
        ydl_opts.update({'format': 'bestvideo+bestaudio/best'})
    try:
        if not os.path.exists('downloads'):
            os.makedirs('downloads')
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(link, download=True)
            filename = ydl.prepare_filename(info)
            if is_audio:
                filename = os.path.splitext(filename)[0] + ".mp3"
                with open(filename, 'rb') as audio:
                    bot.send_audio(message.chat.id, audio, reply_markup=get_language_keyboard())
            else:
                video_path = resolve_download_path(filename)
                if os.path.exists(video_path) and os.path.getsize(video_path) > MAX_VIDEO_SIZE:
                    os.remove(video_path)
                    send_size_warning(message.chat.id, lang)
                    bot.delete_message(message.chat.id, loading_msg.message_id)
                    return
                with open(filename, 'rb') as video:
                    bot.send_video(message.chat.id, video, reply_markup=get_language_keyboard())
        if os.path.exists(filename):
            os.remove(filename)
        if user_id not in vip_users:
            user_data[user_id]["downloads"] += 1
        user_data[user_id]["current_link"] = ""
        push_state_throttled()
        bot.delete_message(message.chat.id, loading_msg.message_id)
    except Exception as e:
        print(f"Error: {e}")
        err_msg = "❌ An error occurred." if lang == "en" else "❌ عذرًا، حدث خطأ أثناء التحميل."
        bot.send_message(message.chat.id, err_msg, reply_markup=get_language_keyboard())

def resolve_download_path(filename):
    if os.path.exists(filename):
        return filename
    base = os.path.splitext(filename)[0]
    for ext in ['.mp4', '.mkv', '.webm', '.m4a', '.mp3']:
        if os.path.exists(base + ext):
            return base + ext
    return filename


def send_size_warning(chat_id, lang):
    no_text, mp3_text = SIZE_BUTTONS.get(lang, SIZE_BUTTONS["en"])
    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton(no_text, callback_data=SIZE_CALLBACK_NO),
        types.InlineKeyboardButton(mp3_text, callback_data=SIZE_CALLBACK_MP3),
    )
    bot.send_message(chat_id, SIZE_WARNING.get(lang, SIZE_WARNING["en"]), reply_markup=markup)


def send_audio_from_link(chat_id, link, lang, user_id):
    status_msg = "🎵 Extracting MP3... please wait." if lang == "en" else "🎵 جاري استخراج صوت MP3... انتظر قليلاً."
    loading_msg = bot.send_message(chat_id, status_msg, reply_markup=types.ReplyKeyboardRemove())
    ydl_opts = {
        'outtmpl': f'downloads/audio_{user_id}_%(id)s.%(ext)s',
        'quiet': True,
        'no_warnings': True,
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
    }
    cookie_file = os.environ.get('YT_COOKIES_FILE')
    if cookie_file and os.path.exists(cookie_file):
        ydl_opts['cookiefile'] = cookie_file
    ydl_opts['extractor_args'] = {'youtube': {'player_client': ['tv', 'android_vr', 'web_safari']}}
    try:
        if not os.path.exists('downloads'):
            os.makedirs('downloads')
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(link, download=True)
            filename = os.path.splitext(ydl.prepare_filename(info))[0] + ".mp3"
        with open(filename, 'rb') as audio:
            bot.send_audio(chat_id, audio, reply_markup=get_language_keyboard())
        if os.path.exists(filename):
            os.remove(filename)
        if user_id not in vip_users:
            user_data[user_id]["downloads"] += 1
        user_data[user_id]["current_link"] = ""
        bot.delete_message(chat_id, loading_msg.message_id)
    except Exception as e:
        print(f"Error: {e}")
        err_msg = "❌ An error occurred." if lang == "en" else "❌ عذرًا، حدث خطأ أثناء التحميل."
        bot.send_message(chat_id, err_msg, reply_markup=get_language_keyboard())


@bot.callback_query_handler(func=lambda call: call.data in [SIZE_CALLBACK_NO, SIZE_CALLBACK_MP3])
def handle_size_choice(call):
    user_id = call.from_user.id
    lang = user_data.get(user_id, {}).get("lang", "ar")
    link = user_data.get(user_id, {}).get("current_link", "")
    bot.answer_callback_query(call.id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    if call.data == SIZE_CALLBACK_NO:
        return
    if not link:
        bot.send_message(call.message.chat.id, "❌ أرسل رابطاً أولاً من فضلك.", reply_markup=get_language_keyboard())
        return
    send_audio_from_link(call.message.chat.id, link, lang, user_id)


if __name__ == '__main__':
    print("Bot is running perfectly...")
    bot.infinity_polling()
