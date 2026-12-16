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

@bot.message_handler(func=lambda message: message.text and 'tiktok.com' in message.text)
def download_tiktok(message):
    raw_url = message.text.strip()
    wait_msg = bot.reply_to(message, "⏳ جاري معالجة الرابط وتحميل الفيديو...")
    video_filename = f"tt_{message.chat.id}_{message.message_id}.mp4"

    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        "Accept": "application/json, text/plain, */*"
    }

    try:
        # 1. فك اختصار الرابط (مثل https://tiktok.com) للحصول على الرابط الأصلي
        session = requests.Session()
        res_redirect = session.get(raw_url, headers=headers, allow_redirects=True, timeout=10)
        full_url = res_redirect.url.split('?')[0]

        # 2. محاولة التحميل عبر واجهة TikWM باستخدام GET
        api_1 = "https://tikwm.com" + "/api/"
        r1 = session.get(api_1, params={'url': full_url, 'hd': 1}, headers=headers, timeout=15)
        
        video_url = None
        music_url = None

        if r1.status_code == 200 and r1.text.strip().startswith('{'):
            data1 = r1.json()
            if data1.get('code') == 0:
                video_url = data1['data'].get('hdplay') or data1['data'].get('play')
                music_url = data1['data'].get('music')

        # 3. مصدر احتياطي تلقائي في حال حظر المصدر الأول
        if not video_url:
            api_2 = "https://eu.org" + "/api/download"
            r2 = session.get(api_2, params={'url': full_url}, headers=headers, timeout=15)
            if r2.status_code == 200 and r2.text.strip().startswith('{'):
                data2 = r2.json()
                video_url = data2.get('video', {}).get('noWatermark')
                music_url = data2.get('music', {}).get('play_url')

        if not video_url:
            bot.edit_message_text("❌ تعذر استخراج الفيديو من السيرفر حالياً. جرب رابطاً آخر.", message.chat.id, wait_msg.message_id)
            return

        # تنزيل الفيديو وإرساله لتليجرام
        vid_data = session.get(video_url, headers=headers, timeout=30).content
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
