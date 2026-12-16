import os
import threading
from flask import Flask
import telebot
from telebot import types
import yt_dlp

# 1. ضع التوكن الخاص بك من BotFather مكان الكلمة بالأسفل
TOKEN = '9134616986:AAET80ZJEUmbz0lPcGgI9feAdfEz_A_z_0k'
bot = telebot.TeleBot(TOKEN)

# 2. خادم ويب صغير لإبقاء البوت مستيقظاً 24 ساعة على Render
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running 24/7!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# 3. أوامر البوت
@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "أهلاً بك! 👋\nأرسل لي رابط فيديو تيك توك وسأقوم بتحميله لك بدون علامة مائية.")

@bot.message_handler(func=lambda message: message.text and 'tiktok.com' in message.text)
def download_tiktok(message):
    url = message.text.strip()
    wait_msg = bot.reply_to(message, "⏳ جاري التحميل، يرجى الانتظار...")
    video_filename = f"video_{message.chat.id}_{message.message_id}.mp4"

    ydl_opts = {
        'outtmpl': video_filename,
        'format': 'best',
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        with open(video_filename, 'rb') as video:
            markup = types.InlineKeyboardMarkup()
            btn_music = types.InlineKeyboardButton("🎵 تحميل الصوت فقط", callback_data=f"audio|{message.message_id}")
            markup.add(btn_music)

            # حفظ الرابط مؤقتاً لاستخدامه عند الضغط على زر الصوت
            bot.send_video(
                message.chat.id, 
                video, 
                caption=f"تم التحميل بنجاح ✅\n{url}",
                reply_markup=markup
            )

        bot.delete_message(message.chat.id, wait_msg.message_id)
    except Exception:
        bot.edit_message_text("❌ فشل التحميل. تأكد أن الرابط صحيح وأن الحساب عام.", message.chat.id, wait_msg.message_id)
    finally:
        if os.path.exists(video_filename):
            os.remove(video_filename)

# التعامل مع زر تحميل الصوت (Music)
@bot.callback_query_handler(func=lambda call: call.data.startswith('audio|'))
def download_audio(call):
    bot.answer_callback_query(call.id, "⏳ جاري استخراج الصوت...")
    # استخراج الرابط من وصف الفيديو
    lines = call.message.caption.split('\n')
    url = lines[-1].strip()
    audio_filename = f"audio_{call.message.chat.id}_{call.message.message_id}.m4a"

    ydl_opts = {
        'outtmpl': audio_filename,
        'format': 'bestaudio/best',
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        with open(audio_filename, 'rb') as audio:
            bot.send_audio(call.message.chat.id, audio, caption="🎵 الصوت الخاص بالفيديو")
    except Exception:
        bot.send_message(call.message.chat.id, "❌ تعذر استخراج الصوت من هذا الفيديو.")
    finally:
        if os.path.exists(audio_filename):
            os.remove(audio_filename)

if __name__ == '__main__':
    threading.Thread(target=run_web).start()
    bot.infinity_polling()
