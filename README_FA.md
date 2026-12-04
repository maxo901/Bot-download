# دانلودر شبکه‌های اجتماعی (پروژه مستقل تلگرام)

ربات دانلود رسانه با Python و موتور yt-dlp؛ از تعداد زیادی وب‌سایت و سرویس رسانه‌ای پشتیبانی می‌کند. پشتیبانی دقیق هر سایت به وضعیت و تغییرات همان سایت و نسخه yt-dlp وابسته است.

## امکانات
- دریافت لینک در تلگرام و انتخاب دانلود ویدیو یا MP3
- پشتیبانی از سایت‌های متعدد تحت پوشش yt-dlp
- پاک‌سازی خودکار فایل‌های موقت
- محدودیت حجم قابل تنظیم برای ارسال تلگرام
- مناسب اجرا در Android/Termux

## نصب در Termux
```bash
pkg update -y && pkg upgrade -y
pkg install python ffmpeg unzip -y
termux-setup-storage
cd ~/storage/downloads
unzip -o SOCIAL_MEDIA_DOWNLOADER.zip
cd SOCIAL_MEDIA_DOWNLOADER
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
```
در فایل `.env` توکن رباتی را که از `@BotFather` گرفته‌ای در `BOT_TOKEN` بگذار. توکن را برای هیچ‌کس نفرست.

## اجرا
```bash
python bot.py
```
یا `bash start.sh`

## استفاده
در ربات `/start` بزن، لینک عمومی را ارسال کن و ویدیو یا MP3 را انتخاب کن.

## تنظیمات
`MAX_UPLOAD_MB=49` سقف پیش‌فرض ارسال است. Bot API معمولی تلگرام محدودیت حجم دارد؛ افزایش این مقدار لزوماً امکان ارسال فایل بزرگ‌تر را فراهم نمی‌کند.

## نکات
- لینک خصوصی، نیازمند ورود، حذف‌شده، پولی یا DRM ممکن است کار نکند.
- این پروژه محدودیت دسترسی یا DRM را دور نمی‌زند.
- فقط محتوایی را دانلود کن که اجازه ذخیره‌سازی آن را داری.
- برای به‌روزرسانی استخراج‌کننده‌ها: `pip install -U yt-dlp`
