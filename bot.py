import asyncio, logging, os, re, shutil, socket, tempfile, ipaddress
from pathlib import Path
from urllib.parse import urlparse
import yt_dlp
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "49"))
MAX_BYTES = MAX_MB * 1024 * 1024
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("social-downloader")
URL_RE = re.compile(r"https?://[^\s<>\"]+", re.I)

def valid_url(url):
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname: return False
        host = p.hostname.lower().rstrip(".")
        if host == "localhost" or host.endswith((".local", ".localhost")): return False
        ip = ipaddress.ip_address(socket.gethostbyname(host))
        return ip.is_global
    except Exception:
        return False

def do_download(url, kind, folder):
    folder.mkdir(parents=True, exist_ok=True)
    opts = {"outtmpl": str(folder / "%(title).70s_%(id)s.%(ext)s"),
            "noplaylist": True, "quiet": True, "no_warnings": True,
            "retries": 2, "fragment_retries": 2, "socket_timeout": 25,
            "restrictfilenames": True}
    if kind == "audio":
        opts.update(format="bestaudio/best", postprocessors=[{
            "key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}])
    else:
        opts.update(format=f"bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b[filesize<={MAX_BYTES}]/best",
                    merge_output_format="mp4")
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        candidates = []
        for item in info.get("requested_downloads") or []:
            if item.get("filepath"): candidates.append(Path(item["filepath"]))
        if not candidates:
            prepared = Path(ydl.prepare_filename(info))
            candidates = [prepared]
            if kind == "audio": candidates.append(prepared.with_suffix(".mp3"))
            if kind == "video": candidates.append(prepared.with_suffix(".mp4"))
        found = [p for p in candidates if p.is_file()]
        if not found: found = [p for p in folder.iterdir() if p.is_file()]
        if not found: raise RuntimeError("Downloaded file not found")
        return max(found, key=lambda p: p.stat().st_size), info.get("title", "دانلود")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! 👋\nلینک عمومی ویدیو یا رسانه را بفرست؛ سپس دانلود ویدیو یا MP3 را انتخاب کن.\n/help")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📥 راهنما:\n۱) لینک را بفرست.\n۲) نوع دانلود را انتخاب کن.\n۳) فایل را دریافت کن.\n\n"
        "موتور yt-dlp از تعداد زیادی سایت پشتیبانی می‌کند؛ پشتیبانی هر سایت ممکن است تغییر کند. "
        "لینک خصوصی، نیازمند ورود، حذف‌شده یا DRM تضمین نمی‌شود. این ربات محدودیت دسترسی را دور نمی‌زند.\n"
        f"سقف ارسال پیش‌فرض: {MAX_MB} مگابایت.\nفقط محتوایی را دانلود کن که اجازه ذخیره آن را داری.")

async def receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    m = URL_RE.search(update.message.text or "")
    if not m:
        await update.message.reply_text("لطفاً لینک کامل با https:// بفرست.")
        return
    url = m.group(0).rstrip(".,);]")
    if not valid_url(url):
        await update.message.reply_text("لینک معتبر یا قابل‌دسترسی عمومی نیست.")
        return
    context.user_data["url"] = url
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🎬 دانلود ویدیو", callback_data="get:video"),
                                InlineKeyboardButton("🎵 دانلود MP3", callback_data="get:audio")]])
    await update.message.reply_text("نوع دانلود را انتخاب کن:", reply_markup=kb)

async def choose(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    url = context.user_data.get("url")
    if not url:
        await q.edit_message_text("لینک منقضی شده؛ دوباره بفرست.")
        return
    kind = q.data.split(":")[1]
    status = await q.edit_message_text("⏳ در حال دانلود... لطفاً صبر کن.")
    await context.bot.send_chat_action(q.message.chat_id, ChatAction.UPLOAD_DOCUMENT)
    folder = Path(tempfile.mkdtemp(prefix="social_dl_"))
    try:
        path, title = await asyncio.to_thread(do_download, url, kind, folder)
        size = path.stat().st_size
        if size > MAX_BYTES:
            await status.edit_text(f"❌ حجم فایل {size/1048576:.1f}MB است؛ سقف فعلی {MAX_MB}MB می‌باشد.")
            return
        caption = "✅ " + str(title)[:850]
        with path.open("rb") as f:
            if kind == "video" and path.suffix.lower() in (".mp4", ".mov", ".m4v"):
                await context.bot.send_video(q.message.chat_id, f, caption=caption,
                    supports_streaming=True, read_timeout=120, write_timeout=120)
            else:
                await context.bot.send_document(q.message.chat_id, f, caption=caption,
                    read_timeout=120, write_timeout=120)
        await status.delete()
    except yt_dlp.utils.DownloadError as e:
        log.warning("Download failed: %s", e)
        await status.edit_text("❌ دانلود نشد؛ ممکن است سایت پشتیبانی نشود یا لینک خصوصی/محدود باشد.")
    except Exception:
        log.exception("Unexpected download error")
        await status.edit_text("❌ خطا هنگام دانلود. لینک دیگری امتحان کن.")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        context.user_data.pop("url", None)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("url", None)
    await update.message.reply_text("عملیات لغو شد.")

def main():
    if not TOKEN:
        raise SystemExit("توکن تنظیم نشده؛ فایل .env.example را به .env تبدیل و BOT_TOKEN را وارد کن.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(choose, pattern=r"^get:(video|audio)$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive))
    log.info("Social Media Downloader started")
    app.run_polling()

if __name__ == "__main__":
    main()
