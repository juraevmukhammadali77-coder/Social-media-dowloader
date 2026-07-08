# Universal Video Downloader Bot

YouTube, YouTube Shorts, TikTok, Instagram, Facebook va Pinterest'dan video yuklab beruvchi Telegram bot.

## Qanday ishlaydi

1. Foydalanuvchi botga video havolasini yuboradi
2. Bot `yt-dlp` yordamida videoni serverga yuklab oladi
3. Video Telegram orqali foydalanuvchiga qaytarib yuboriladi
4. Vaqtinchalik fayl serverdan avtomatik o'chiriladi

## O'rnatish

```bash
# 1. Kutubxonalarni o'rnatish
pip install -r requirements.txt

# 2. ffmpeg o'rnatish (video/audio birlashtirish uchun kerak)
# Ubuntu/Debian:
sudo apt install ffmpeg
# Windows: https://ffmpeg.org/download.html dan yuklab, PATH ga qo'shing

# 3. .env faylini sozlash
cp .env.example .env
# .env faylini oching va BOT_TOKEN qatoriga @BotFather bergan tokenni qo'ying

# 4. Botni ishga tushirish
python bot.py
```

## Muhim eslatmalar

- **Fayl hajmi chegarasi**: Oddiy Telegram Bot API bilan botlar maksimal ~50MB
  hajmdagi videoni yubora oladi. Agar katta videolarni ham yuborishni xohlasangiz,
  **local Bot API server** o'rnatishingiz kerak bo'ladi (u holda limit 2GB gacha chiqadi).
- **Instagram/Facebook**: ba'zi profil yoki postlar yopiq (private) bo'lsa, yuklab
  bo'lmaydi — bu platformaning o'zi tomonidan qo'yilgan cheklov.
- **Cookies kerak bo'lishi mumkin**: Instagram va Facebook ba'zida login talab
  qiladi. Agar ko'plab xatolik chiqsa, `yt-dlp` uchun cookies faylidan
  foydalanish kerak bo'ladi (`--cookies-from-browser` yoki `cookiefile` opsiyasi,
  buni keyinroq qo'shib beraman agar kerak bo'lsa).
- **Qonuniylik**: Foydalanuvchilarga faqat o'ziga tegishli yoki ruxsat etilgan
  kontentni yuklab olish tavsiya etiladi — mualliflik huquqi masalalariga e'tibor bering.

## Hostingga qo'yish

Oldingi loyihalaringizdagi kabi Render.com'ning free tier'ida ishga tushirsangiz
bo'ladi, lekin ikkita narsaga e'tibor bering:

1. Render'ning free instance'lari **vaqtinchalik disk** ga ega — bu bot vaqtinchalik
   video fayllarni faqat yuklab-yuborish jarayonida ishlatadi va keyin o'chiradi,
   shuning uchun muammo bo'lmaydi.
2. `ffmpeg` build muhitida borligiga ishonch hosil qiling (Render'ning standart
   Python image'ida odatda mavjud, aks holda `apt.txt` fayliga `ffmpeg` qo'shing).

## Kengaytirish g'oyalari

- Yuklab olishlar sonini SQLite'da saqlab, foydalanuvchi statistikasini yuritish
- Kunlik/oylik limit qo'yib, undan keyin reklama ko'rsatish yoki to'lov so'rash
- Audio-only (mp3) yuklab olish tugmasini qo'shish
- Inline tugmalar orqali sifat tanlash (720p / 480p va h.k.)
