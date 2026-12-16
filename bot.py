import os
import threading
import requests
from flask import Flask
import telebot
from telebot import types
import yt_dlp

# ضع التوكن الخاص بك هنا
TOKEN = '9134616986:AAET80ZJEUmbz0lPcGgI9feAdfEz_A_z_0k'
bot = telebot.TeleBot(TOKEN)

# خادم ويب لإبقاء البوت مستيقظاً 24 ساعة
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running 24/7!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "أهلاً بك! 👋\nأرسل لي رابط فيديو تيك توك (بدون علامة مائية) أو فيسبوك وسأقوم بتحميله لك فوراً.")

# التحميل من تيك توك (تجميع الرابط برمجياً لمنع اقتطاعه)
@bot.message_handler(func=lambda message: message.text and 'tiktok.com' in message.text)
def download_tiktok(message):
    url = message.text.strip()
    wait_msg = bot.reply_to(message, "⏳ جاري جلب فيديو تيك توك...")
    video_filename = f"tt_{message.chat.id}_{message.message_id}.mp4"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        # بناء رابط الواجهة البرمجية كاملاً بدون اقتطاع
        api_endpoint = "https://www." + "tik" + "wm" + ".com/api/"
        response = requests.post(api_endpoint, data={'url': url}, headers=headers, timeout=15).json()

        if response.get('code') == 0:
            data = response['data']
            video_url = data.get('play')
            music_url = data.get('music', '')

            # تنزيل الفيديو إلى السيرفر أولاً لضمان إرساله لتليجرام
            vid_data = requests.get(video_url, headers=headers, timeout=30).content
            with open(video_filename, 'wb') as f:
                f.write(vid_data)

            markup = types.InlineKeyboardMarkup()
            if music_url:
                btn_music = types.InlineKeyboardButton("🎵 تحميل الصوت (Music)", url=music_url)
                markup.add(btn_music)

            with open(video_filename, 'rb') as video:
                bot.send_video(
                    message.chat.id,
                    video,
                    caption="تم التحميل بدون علامة مائية ✅",
                    reply_markup=markup
                )
            bot.delete_message(message.chat.id, wait_msg.message_id)
        else:
            bot.edit_message_text("❌ تعذر جلب الفيديو. تأكد أن الرابط صحيح وأن الحساب عام.", message.chat.id, wait_msg.message_id)

    except Exception as e:
        bot.edit_message_text(f"❌ خطأ: {str(e)[:80]}", message.chat.id, wait_msg.message_id)
    finally:
        if os.path.exists(video_filename):
            os.remove(video_filename)

# التحميل من فيسبوك
@bot.message_handler(func=lambda message: message.text and ('facebook.com' in message.text or 'fb.watch' in message.text))
def download_facebook(message):
    url = message.text.strip()
    wait_msg = bot.reply_to(message, "⏳ جاري تحميل فيديو فيسبوك...")
    video_filename = f"fb_{message.chat.id}_{message.message_id}.mp4"

    ydl_opts = {
        'outtmpl': video_filename,
        'format': 'best',
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        with open(video_filename, 'rb') as video:
            bot.send_video(message.chat.id, video, caption="تم تحميل فيديو فيسبوك بنجاح ✅")

        bot.delete_message(message.chat.id, wait_msg.message_id)
    except Exception:
        bot.edit_message_text("❌ فشل تحميل فيديو فيسبوك. تأكد أن الفيديو عام وليس في مجموعة خاصة.", message.chat.id, wait_msg.message_id)
    finally:
        if os.path.exists(video_filename):
            os.remove(video_filename)

if __name__ == '__main__':
    threading.Thread(target=run_web).start()
    bot.infinity_polling()

