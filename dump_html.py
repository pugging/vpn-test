#!/usr/bin/env python3
"""
Скрипт для сохранения HTML страницы теста
"""
import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def main():
    print("Подключаюсь к Chrome...")
    
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", os.getenv("CHROME_DEBUGGER_ADDRESS", "127.0.0.1:9222"))
    driver = webdriver.Chrome(options=chrome_options)
    
    print(f"✅ Подключено!")
    print(f"   URL: {driver.current_url[:60]}...")
    
    # Получаем HTML
    html = driver.page_source
    
    # Сохраняем
    filename = f"page_dump_{int(time.time())}.html"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"\n[OK] Сохранено в {filename}")
    print(f"    Размер: {len(html):,} символов")

if __name__ == "__main__":
    main()
