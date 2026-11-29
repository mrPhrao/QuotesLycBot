import os
import json
import requests

import dotenv
dotenv.load_dotenv()

def check_internet():
    try:
        response = requests.get("https://api.telegram.org", timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False

def check_files():
    required_files = ["config.json", "script.py", "bot.py", "reports", ".env"]
    missing = [f for f in required_files if not os.path.exists(f)]
    if missing:
        print(f"❌ Отсутствуют файлы/папки: {', '.join(missing)}")
        return False
    return True

def check_config_json():
    try:
        with open("config.json", "r") as f:
            config = json.load(f)
        
        required_keys = ["SAKURA_CHAT_ID", "PHRAO_CHAT_ID", "CHANNEL", "DAYS"]
        missing_keys = [k for k in required_keys if k not in config]
        
        if missing_keys:
            print(f"❌ В config.json отсутствуют ключи: {', '.join(missing_keys)}")
            return False
        return True
    except json.JSONDecodeError:
        print("❌ Ошибка: config.json содержит невалидный JSON (проверьте запятые и кавычки).")
        return False
    except Exception as e:
        print(f"❌ Ошибка при чтении config.json: {e}")
        return False

def check_env_tokens():
    required_env = ["BOT_TOKEN", "API_ID", "API_HASH"]
    missing = [env for env in required_env if not os.getenv(env)]
    if missing:
        print(f"❌ В .env отсутствуют переменные: {', '.join(missing)}")
        return False
    return True

def check_telethon_session():
    session_files = ["session.session", "session.sqlite", "anon.session"]
    found = any(os.path.exists(f) for f in session_files)
    if not found:
        print("⚠️ Внимание: Файл сессии Telethon не найден. Возможно, script.py зависнет с запросом кода подтверждения.")
        return False
    return True

def check_python_dependencies():
    required_libs = ["telebot", "telethon", "requests", "dotenv"]
    missing = []
    for lib in required_libs:
        try:
            __import__(lib)
        except ImportError:
            missing.append(lib)
            
    if missing:
        print(f"❌ Не установлены библиотеки: {', '.join(missing)}")
        return False
    return True

def run_all_tests():
    print("=" * 40)
    print("ЗАПУСК HEALTHCHECK")
    print("=" * 40)
    
    print("[1/5] Проверка файлов...")
    if not check_files():
        return False
        
    print("[2/5] Проверка config.json...")
    if not check_config_json():
        return False

    print("[3/5] Проверка токенов (.env)...")
    if not check_env_tokens():
        return False

    print("[4/5] Проверка зависимостей...")
    if not check_python_dependencies():
        return False

    print("[5/5] Проверка сети и сессии...")
    if not check_internet():
        print("❌ Ошибка: нет доступа к Telegram API (проверьте VPN).")
        return False
    if not check_telethon_session():
        print("🚨 Прерывание: сессия Telethon не активна. Требуется ввод кода.")
        return False

    print("=" * 40)
    print("✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО")
    print("=" * 40)
    return True
