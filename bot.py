import os
import threading
import requests
from flask import Flask
import telebot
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

# تحميل فيديوهات تيك توك وفيسبوك مباشرة بدون حظر
@bot.message_handler(func=lambda message: message.text and ('tiktok.com' in message.text or 'facebook.com' in message.text or 'fb.watch' in message.text))
def download_video(message):
    raw_url = message.text.strip()
    wait_msg = bot.reply_to(message, "⏳ جاري التحميل، يرجى الانتظار...")
    video_filename = f"vid_{message.chat.id}_{message.message_id}.mp4"

    try:
        # فك اختصار الرابط أولاً إذا كان رابط تيك توك مختصر (vt.tiktok)
        if 'https://tiktok.com' in raw_url or 'https://tiktok.com' in raw_url:
            headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"}
            res = requests.get(raw_url, headers=headers, allow_redirects=True, timeout=10)
            target_url = res.url.split('?')[0]
        else:
            target_url = raw_url

        # إعدادات التحميل المباشر مع انتحال هوية تطبيق الهاتف لتجاوز الحظر
        ydl_opts = {
            'outtmpl': video_filename,
            'format': 'best[ext=mp4]/best',
            'quiet': True,
            'no_warnings': True,
            'extractor_args': {
                'tiktok': {
                    'app_version': ['34.1.2'],
                    'manifest_app_version': ['2023401020'],
                    'api_hostname': ['https://tiktokv.com']
                }
            },
            'http_headers': {
                'User-Agent': 'com.zhiliaoapp.musically/2023401020 (Linux; U; Android 13; en_US; Pixel 7; Build/TD1A.220804.031; Cronet/58.0.2991.0)'
            }
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([target_url])

        with open(video_filename, 'rb') as video:
            bot.send_video(
                message.chat.id,
                video,
                caption="تم التحميل بنجاح بدون علامة مائية ✅"
            )

        bot.delete_message(message.chat.id, wait_msg.message_id)

    except Exception as e:
        bot.edit_message_text(f"❌ تعذر التحميل: {str(e)[:90]}", message.chat.id, wait_msg.message_id)
    finally:
        if os.path.exists(video_filename):
            os.remove(video_filename)

if __name__ == '__main__':
    threading.Thread(target=run_web).start()
    bot.infinity_polling()
