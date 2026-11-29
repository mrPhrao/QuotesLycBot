import os
import sys
import json
import subprocess
import time
import requests
import dotenv

try:
    import healthcheck
except ImportError:
    print("❌ Ошибка: файл healthcheck.py не найден в папке.")
    sys.exit(1)

dotenv.load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

with open("config.json", "r") as f:
    config = json.load(f)

PHRAO_CHAT_ID = config["PHRAO_CHAT_ID"]
DEBUG = config.get("DEBUG", False)

if DEBUG:
    SAKURA_CHAT_ID = PHRAO_CHAT_ID
else:   
    SAKURA_CHAT_ID = config["SAKURA_CHAT_ID"]

def get_last_report(reports_dir="reports") -> str | None:
    """Ищет самый свежий JSON-отчет, игнорируя пример."""
    if not os.path.exists(reports_dir):
        return None
        
    files = [
        os.path.join(reports_dir, f)
        for f in os.listdir(reports_dir)
        if f.endswith(".json") and f != "report_example.json" 
    ]
    if not files:
        return None
    return max(files, key=os.path.getmtime)

def build_message(report_filename: str) -> str:
    with open(report_filename, "r", encoding="utf-8") as f:
        report = json.load(f)

    top = report.get("top_quote")
    lines = []

    if top:
        lines.append("🏆 Самая популярная цитата:")
        lines.append(top["quote"])
        lines.append(f"— {top['author']} · ❤️ {top['reaction_count']}")
        lines.append("")

    lines.append("✍️ Топ авторов:")
    for a in report["top_authors"]:
        lines.append(f"• {a['author']} — {a['reaction_count']}❤️")

    return "\n".join(lines)

def send_telegram_message(chat_id, text, parse_mode=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    if parse_mode:
        payload["parse_mode"] = parse_mode
        
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"Ошибка при отправке сообщения в {chat_id}: {e}")
        return False

def main():
    print("--- Старт autorun.py ---")

    print("🔍 Запуск проверок (healthcheck)...")
    if not healthcheck.run_all_tests():
        print("🚨 Проверки не пройдены. Автозапуск отменен.")
        send_telegram_message(
            PHRAO_CHAT_ID, 
            "🚨 **Автозапуск /report не удался.**\n\nПричина: не пройден healthcheck (проверьте VPN, интернет или логи)."
        )
        sys.exit(1)

    print("⏳ Запуск юзербота (script.py)...")
    start_time = time.time()
    
    try:
        result = subprocess.run(
            [sys.executable, "script.py"],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode != 0:
            error_msg = result.stderr.strip() or result.stdout.strip() or "Неизвестная ошибка"
            short_error = error_msg[-3000:] 
            
            print(f"🚨 Юзербот упал:\n{short_error}")
            send_telegram_message(
                PHRAO_CHAT_ID, 
                f"🚨 **Автозапуск: Юзербот (script.py) упал с ошибкой.**\n\nЛог:\n`{short_error}`",
                parse_mode="Markdown"
            )
            sys.exit(1)
            
    except subprocess.TimeoutExpired:
        print("🚨 Юзербот превысил время выполнения (300 сек).")
        send_telegram_message(
            PHRAO_CHAT_ID, 
            "🚨 **Автозапуск: Прерван.**\n\nПричина: script.py работал слишком долго (более 5 минут). Возможно, завис VPN или Telethon ждет ввода кода."
        )
        sys.exit(1)
        
    print(f"✅ Юзербот успешно завершил работу за {time.time() - start_time:.2f} сек.")

    print("📄 Поиск свежего отчета...")
    last_report_file = get_last_report()
    if not last_report_file:
        print("🚨 Отчет не найден.")
        send_telegram_message(PHRAO_CHAT_ID, "🚨 Автозапуск: Парсер отработал, но JSON-отчет не найден.")
        sys.exit(1)

    report_text = build_message(last_report_file)
    
    print(f"📤 Отправка отчета в канал (ID: {SAKURA_CHAT_ID})...")
    if send_telegram_message(SAKURA_CHAT_ID, report_text):
        print("✅ Отчет опубликован в канал.")
        
        send_telegram_message(
            PHRAO_CHAT_ID, 
            f"✅ **Автозапуск успешен!** Отчет отправлен!"
        )
    else:
        print("❌ Не удалось отправить отчет в канал.")
        send_telegram_message(PHRAO_CHAT_ID, "❌ Автозапуск: Не удалось отправить отчет в канал (ошибка API).")

    print("--- Autorun успешно завершен ---")


main()