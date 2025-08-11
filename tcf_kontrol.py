import requests
import json
import time
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, JobQueue

# --- Ayarlar ---
TOKEN = "8262458003:AAGGGT0j5XsbhyS_JfvE9l9sC9Jn80hHtpA"
URL = "https://www.tcf.gov.tr/faaliyetler/"
VERI_DOSYASI = "kayitli_veriler.json"
KONTROL_ARALIGI = 300  # saniye (5 dakika)

# --- Veri Fonksiyonları ---
def veriyi_yukle():
    try:
        with open(VERI_DOSYASI, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"kullanicilar": [], "duyurular": {}}

def veriyi_kaydet(veri):
    try:
        with open(VERI_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[HATA] Veri kaydedilirken hata oluştu: {e}")

# --- Başlangıç Komutu ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    veri = veriyi_yukle()

    if user_id not in veri["kullanicilar"]:
        veri["kullanicilar"].append(user_id)
        veriyi_kaydet(veri)
        print(f"Yeni kullanıcı eklendi: {user_id}")
        await update.message.reply_text("✅ Takip başlatıldı! Yeni faaliyetlerde sana haber vereceğim.")
    else:
        await update.message.reply_text("📌 Zaten takiptesin.")

# --- Web Sitesini Kontrol Et ---
async def faaliyet_kontrol(context: ContextTypes.DEFAULT_TYPE):
    veri = veriyi_yukle()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }

    try:
        response = requests.get(URL, headers=headers, timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"[HATA] Siteye erişilemedi: {e}")
        return

    soup = BeautifulSoup(response.text, "html.parser")
    linkler = []

    for link in soup.find_all("a"):
        href = link.get("href")
        if href and "/faaliyetler/" in href:
            if href.startswith("http"):
                tam_link = href
            else:
                tam_link = f"https://www.tcf.gov.tr{href}"
            linkler.append(tam_link)

    simdi = time.strftime("%Y-%m-%d %H:%M:%S")
    yeni_duyurular = []

    for link in set(linkler):
        if link not in veri["duyurular"]:
            veri["duyurular"][link] = simdi
            yeni_duyurular.append(link)

    if yeni_duyurular:
        for kullanici in veri["kullanicilar"]:
            for link in yeni_duyurular:
                try:
                    await context.bot.send_message(chat_id=kullanici, text=f"🆕 Yeni faaliyet:\n{link}")
                except Exception as e:
                    print(f"[HATA] {kullanici} kişisine mesaj gönderilemedi: {e}")
        veriyi_kaydet(veri)
        print(f"[{simdi}] {len(yeni_duyurular)} yeni faaliyet gönderildi.")
    else:
        print(f"[{simdi}] Yeni faaliyet yok.")

# --- Botu Başlat ---
def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    job_queue: JobQueue = app.job_queue
    job_queue.run_repeating(faaliyet_kontrol, interval=KONTROL_ARALIGI, first=5)
    print("✅ Bot çalışıyor...")
    app.run_polling()

if __name__ == "__main__":
    main()
