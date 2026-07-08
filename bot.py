"""
Universal Video Downloader Telegram Bot
Qo'llab-quvvatlaydi: YouTube, YouTube Shorts, TikTok, Instagram, Facebook, Pinterest

Ishlatilgan kutubxonalar:
- aiogram 3.x   -> Telegram Bot API bilan ishlash
- yt-dlp        -> videolarni yuklab olish (deyarli barcha platformalarni qo'llab-quvvatlaydi)

Ishga tushirish:
    1) .env faylida BOT_TOKEN ni to'ldiring
    2) pip install -r requirements.txt
    3) python bot.py
"""

import asyncio
import logging
import os
import re
import tempfile
import uuid
from pathlib import Path

import yt_dlp
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode, ChatAction
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, FSInputFile
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Sozlamalar
# ---------------------------------------------------------------------------

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
# Telegram bot orqali yuborish mumkin bo'lgan fayl hajmi chegarasi (baza uchun 50MB,
# agar botingiz local Bot API server orqali ishlasa buni 2000MB gacha oshirish mumkin)
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("video_downloader_bot")


def configure_ffmpeg_path():
    # System PATH dan tashqari, winget orqali o'rnatilgan ffmpeg ni avtomatik qidirib topish
    appdata = os.getenv("LOCALAPPDATA", "")
    if appdata:
        winget_dir = os.path.join(appdata, "Microsoft", "WinGet", "Packages")
        if os.path.exists(winget_dir):
            for root, dirs, files in os.walk(winget_dir):
                if "ffmpeg.exe" in files:
                    os.environ["PATH"] = root + os.pathsep + os.environ.get("PATH", "")
                    logger.info(f"FFmpeg topildi va PATH ga qo'shildi: {root}")
                    return
    logger.warning("FFmpeg winget papkasidan topilmadi. Tizim PATH idan foydalaniladi.")


configure_ffmpeg_path()


# ---------------------------------------------------------------------------
# Qo'llab-quvvatlanadigan platformalarni aniqlash uchun regex
# ---------------------------------------------------------------------------

URL_PATTERNS = {
    "YouTube": re.compile(r"(youtube\.com|youtu\.be)", re.I),
    "TikTok": re.compile(r"tiktok\.com", re.I),
    "Instagram": re.compile(r"instagram\.com", re.I),
    "Facebook": re.compile(r"(facebook\.com|fb\.watch)", re.I),
    "Pinterest": re.compile(r"pinterest\.(com|[a-z]{2})|pin\.it", re.I),
}

GENERIC_URL_RE = re.compile(r"https?://\S+")


def detect_platform(url: str) -> str | None:
    for name, pattern in URL_PATTERNS.items():
        if pattern.search(url):
            return name
    return None


# ---------------------------------------------------------------------------
# yt-dlp bilan yuklab olish (bloklovchi funksiya - executor'da chaqiriladi)
# ---------------------------------------------------------------------------

def download_video(url: str, out_dir: str) -> dict:
    """
    Berilgan URL dan videoni yuklab oladi.
    Qaytaradi: {"path": str, "title": str} yoki xato bo'lsa Exception ko'taradi.
    """
    output_template = os.path.join(out_dir, "%(id)s.%(ext)s")

    ydl_opts = {
        "outtmpl": output_template,
        # eng yaxshi sifat, lekin fayl hajmi chegarasidan oshmasin deb mp4 formatga
        # ustunlik beramiz (bir nechta stream birlashtirilganda ffmpeg kerak bo'ladi)
        "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "restrictfilenames": True,
        "max_filesize": MAX_FILE_SIZE_MB * 1024 * 1024,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filepath = ydl.prepare_filename(info)

        logger.info(f"yt-dlp tayyorlagan fayl nomi: {filepath}")

        # merge_output_format tufayli kengaytma o'zgargan bo'lishi mumkin
        if not os.path.exists(filepath):
            base, _ = os.path.splitext(filepath)
            candidate = base + ".mp4"
            if os.path.exists(candidate):
                filepath = candidate
                logger.info(f"Fayl topildi (MP4 candidate): {filepath}")
            else:
                # Agar fayl baribir topilmasa, vaqtinchalik papkadagi barcha fayllarni ko'ramiz
                logger.warning(f"Tayyorlangan fayl topilmadi: {filepath}. Papka tarkibi tekshirilmoqda...")
                if os.path.exists(out_dir):
                    files_in_dir = os.listdir(out_dir)
                    logger.warning(f"Papka tarkibi: {files_in_dir}")
                    if files_in_dir:
                        # Birinchi faylni tanlab ko'ramiz
                        filepath = os.path.join(out_dir, files_in_dir[0])
                        logger.info(f"Papkadagi birinchi muqobil fayl tanlandi: {filepath}")

        return {
            "path": filepath,
            "title": info.get("title") or "video",
        }


# ---------------------------------------------------------------------------
# Bot handlerlari
# ---------------------------------------------------------------------------

dp = Dispatcher()

WELCOME_TEXT = (
    "👋 Salom! Men video yuklab beruvchi botman.\n\n"
    "Menga quyidagi platformalardan havola (link) yuboring, men videoni yuklab, "
    "shu yerga tashlab beraman:\n\n"
    "▫️ YouTube / YouTube Shorts\n"
    "▫️ TikTok\n"
    "▫️ Instagram (Reels, Post)\n"
    "▫️ Facebook\n"
    "▫️ Pinterest\n\n"
    f"⚠️ Eslatma: Telegram orqali yuborilishi mumkin bo'lgan fayl hajmi cheklangan "
    f"(~{MAX_FILE_SIZE_MB}MB). Juda uzun/og'ir videolar yuklanmasligi mumkin."
)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(WELCOME_TEXT)


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(WELCOME_TEXT)


@dp.message(F.text)
async def handle_link(message: Message):
    text = message.text.strip()
    match = GENERIC_URL_RE.search(text)

    if not match:
        await message.answer(
            "❗️ Iltimos, video havolasini (link) yuboring.\n"
            "Masalan: https://www.tiktok.com/@user/video/..."
        )
        return

    url = match.group(0)
    platform = detect_platform(url)

    if platform is None:
        await message.answer(
            "❗️ Bu havola qo'llab-quvvatlanadigan platformalardan emasga o'xshaydi.\n"
            "YouTube, TikTok, Instagram, Facebook yoki Pinterest havolasini yuboring."
        )
        return

    status_msg = await message.answer(f"⏳ {platform} dan video topilmoqda, biroz kuting...")
    await message.bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_VIDEO)

    with tempfile.TemporaryDirectory(prefix=f"vd_{uuid.uuid4().hex}_") as tmp_dir:
        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(None, download_video, url, tmp_dir)

            filepath = Path(result["path"])
            title = result["title"]

            if not filepath.exists():
                raise FileNotFoundError("Yuklab olingan fayl topilmadi")

            size_mb = filepath.stat().st_size / (1024 * 1024)
            if size_mb > MAX_FILE_SIZE_MB:
                await status_msg.edit_text(
                    f"❌ Video hajmi {size_mb:.1f}MB, bu Telegram limiti "
                    f"({MAX_FILE_SIZE_MB}MB) dan katta. Yuborib bo'lmaydi."
                )
                return

            await status_msg.edit_text("📤 Video yuborilmoqda...")
            await message.answer_video(
                video=FSInputFile(filepath),
                caption=f"✅ {title}\n\n📥 @{(await message.bot.me()).username}",
            )
            await status_msg.delete()

        except yt_dlp.utils.DownloadError as e:
            logger.warning("Download error for %s: %s", url, e)
            await status_msg.edit_text(
                "❌ Videoni yuklab bo'lmadi. Sabablari:\n"
                "• Havola noto'g'ri yoki video o'chirilgan\n"
                "• Profil/post yopiq (private)\n"
                "• Platform tomonidan vaqtincha bloklangan\n\n"
                "Boshqa havola bilan urinib ko'ring."
            )
        except Exception as e:  # umumiy xatolik
            logger.exception("Unexpected error for %s", url)
            await status_msg.edit_text(
                "❌ Kutilmagan xatolik yuz berdi. Birozdan so'ng qayta urinib ko'ring."
            )


# ---------------------------------------------------------------------------
# Ishga tushirish
# ---------------------------------------------------------------------------

async def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "BOT_TOKEN topilmadi. .env faylida BOT_TOKEN=... qatorini to'ldiring."
        )

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    logger.info("Bot ishga tushmoqda...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
