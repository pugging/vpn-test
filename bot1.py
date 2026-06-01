import time
import json
import os
import re
import getpass
import sys
import platform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import StaleElementReferenceException
from difflib import SequenceMatcher

def load_local_env(filename=".env"):
    """Loads simple KEY=VALUE pairs from a local .env file if present."""
    if not os.path.exists(filename):
        return

    with open(filename, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
DEFAULT_GEMINI_FALLBACK_MODELS = ("gemini-3.1-pro", "gemini-2.5-flash")
CHROME_DEBUGGER_ADDRESS = os.getenv("CHROME_DEBUGGER_ADDRESS", "127.0.0.1:9222")
BOT_TRIGGER = os.getenv("BOT_TRIGGER", "console").strip().lower()
model = None

TEST_URL_KEYWORDS = ("quiz", "attempt", "practice_test")
UNSCRIPTABLE_URL_PREFIXES = (
    "chrome://",
    "chrome-extension://",
    "devtools://",
    "edge://",
    "about:",
)


def get_gemini_api_key():
    """Gets the Gemini key from env or a hidden terminal prompt without saving it."""
    global GEMINI_API_KEY
    if GEMINI_API_KEY:
        return GEMINI_API_KEY

    try:
        if not sys.stdin.isatty():
            entered_key = ""
        else:
            entered_key = getpass.getpass("GEMINI_API_KEY (ввод скрыт, на диск не сохраняется): ").strip()
    except (EOFError, KeyboardInterrupt):
        entered_key = ""

    if entered_key:
        GEMINI_API_KEY = entered_key
        return GEMINI_API_KEY

    raise RuntimeError("GEMINI_API_KEY не задан. Вставь ключ в скрытый ввод или добавь его в .env.")


def get_gemini_model():
    """Creates the Gemini model lazily so DB-only modes work without AI deps."""
    global model
    if model is not None:
        return model

    api_key = get_gemini_api_key()

    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("Не установлен пакет google-genai. Установи его: .venv/bin/python -m pip install google-genai") from exc

    model = genai.Client(api_key=api_key)
    return model


def ensure_ai_ready():
    """Checks AI setup once before entering modes that depend on Gemini."""
    try:
        get_gemini_model()
        return True
    except RuntimeError as exc:
        print(f"[AI] {exc}")
        return False


def trigger_name():
    """Human-readable manual trigger name for the active input mode."""
    if BOT_TRIGGER == "keyboard":
        return "ПРАВЫЙ SHIFT"
    return "ENTER"


def get_gemini_model_chain():
    """Returns the ordered Gemini fallback chain without duplicates."""
    configured_models = os.getenv("GEMINI_MODELS", "").strip()
    if configured_models:
        candidates = [item.strip() for item in configured_models.split(",")]
    else:
        candidates = [GEMINI_MODEL, *DEFAULT_GEMINI_FALLBACK_MODELS]

    chain = []
    seen = set()
    for candidate in candidates:
        if candidate and candidate not in seen:
            chain.append(candidate)
            seen.add(candidate)
    return chain or [GEMINI_MODEL]


def generate_gemini_content(client, prompt, model_chain):
    """Returns the first non-empty Gemini answer and the model that produced it."""
    last_error = None

    for index, model_name in enumerate(model_chain):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            answer_text = (response.text or "").strip()
            if answer_text:
                return answer_text, model_name
            last_error = "empty response"
        except Exception as exc:
            last_error = str(exc)

        next_model = model_chain[index + 1] if index + 1 < len(model_chain) else None
        if next_model:
            print(
                f"[HOTKEY] Fallback | {model_name} -> {next_model} | причина: {compact_log_text(last_error)}",
                flush=True,
            )

    return f"Error: {last_error or 'empty response'}", None


def chrome_debug_port(debugger_address=CHROME_DEBUGGER_ADDRESS):
    """Returns the port part of Chrome's debugger address."""
    return str(debugger_address).rsplit(":", 1)[-1]


def build_chrome_debug_command(system_name=None, debugger_address=CHROME_DEBUGGER_ADDRESS):
    """Builds a user-run command that starts Chrome with the expected debug port."""
    system_name = system_name or platform.system()
    port = chrome_debug_port(debugger_address)

    if system_name == "Darwin":
        return (
            'open -na "Google Chrome" --args '
            f"--remote-debugging-port={port} "
            '--user-data-dir="$HOME/.chrome-quiz-bot"'
        )

    if system_name == "Windows":
        return (
            'start "" "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" '
            f"--remote-debugging-port={port} "
            '--user-data-dir="%LOCALAPPDATA%\\ChromeQuizBot"'
        )

    return (
        "google-chrome "
        f"--remote-debugging-port={port} "
        '--user-data-dir="$HOME/.chrome-quiz-bot"'
    )


def create_chrome_driver():
    """Connects Selenium to an already running Chrome debugger endpoint."""
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", CHROME_DEBUGGER_ADDRESS)
    return webdriver.Chrome(options=chrome_options)


def connect_to_chrome():
    """Waits until a debug-enabled Chrome is available, then connects Selenium."""
    printed_help = False
    attempts = 0

    while True:
        try:
            return create_chrome_driver()
        except KeyboardInterrupt:
            raise
        except Exception as exc:
            attempts += 1
            if not printed_help:
                printed_help = True
                print("❌ Chrome не отвечает на debug-порту.")
                print(f"   Ожидаемый адрес: {CHROME_DEBUGGER_ADDRESS}")
                print("   Запусти отдельный Chrome для бота этой командой:")
                print(f"   {build_chrome_debug_command()}")
                print("   После запуска Chrome программа подключится сама. Ctrl+C — выход.")
                print(f"   Детали первой ошибки: {exc}")
            elif attempts % 10 == 0:
                print(f"[CHROME] Всё ещё жду {CHROME_DEBUGGER_ADDRESS}...", flush=True)
            time.sleep(1)


def is_probable_test_url(url):
    """Detects likely quiz/test pages without depending on this repository."""
    normalized = str(url or "").lower()
    if any(keyword in normalized for keyword in TEST_URL_KEYWORDS):
        return True
    return re.search(r"(^|[/:?&#._=-])(test|exam)([/:?&#._=-]|$)", normalized) is not None


def is_scriptable_browser_url(url):
    """Returns whether Selenium can safely inject the hotkey listener into this page."""
    normalized = str(url or "").lower()
    return bool(normalized) and not normalized.startswith(UNSCRIPTABLE_URL_PREFIXES)


def switch_to_preferred_tab(driver):
    """Switches Selenium to a likely test tab, falling back to any scriptable page."""
    fallback_handle = None

    for handle in driver.window_handles:
        try:
            driver.switch_to.window(handle)
            current_url = driver.current_url
        except Exception:
            continue

        if is_probable_test_url(current_url):
            print(f"   📍 Найдена вкладка с тестом: {current_url[:80]}...")
            return handle

        if fallback_handle is None and is_scriptable_browser_url(current_url):
            fallback_handle = handle

    if fallback_handle is not None:
        driver.switch_to.window(fallback_handle)
        print(f"   📍 Жду тест во вкладках. Сейчас активна: {driver.current_url[:80]}...")
        return fallback_handle

    return None

# --- ЭВРИСТИЧЕСКИЕ СЕЛЕКТОРЫ (пробуем по очереди) ---
QUESTION_SELECTORS = [
    "div.que",                      # Стандартный Moodle
    "div.formulation",              # Moodle формулировка вопроса
    "[class*='question']",          # Любой класс с question
    "div[id*='question']",          # ID с question
]

QUESTION_TEXT_SELECTORS = [
    ".qtext",
    ".question-text",
    "[class*='questiontext']",
    ".formulation p",               # Moodle
    "p",                            # Fallback
]

ANSWER_SELECTORS = [
    ".answer div.r0, .answer div.r1",
    ".answer label",
    "[class*='answer'] label",
    ".formulation .answer label",   # Moodle
]


def find_elements_by_selectors(parent, selectors, find_all=True):
    """Пробует селекторы по очереди, возвращает первый успешный результат"""
    for sel in selectors:
        try:
            if find_all:
                elements = parent.find_elements(By.CSS_SELECTOR, sel)
            else:
                elements = [parent.find_element(By.CSS_SELECTOR, sel)]
            # Возвращаем если нашли хоть один элемент
            if elements:
                return elements, sel
        except:
            continue
    return [], None


def find_best_match(ai_answer, options):
    """Fuzzy matching — находит лучшее совпадение"""
    if not options:
        return None, None, 0
    
    best_option = None
    best_element = None
    best_score = 0
    
    for opt_text, opt_element in options:
        score = SequenceMatcher(None, ai_answer.lower(), opt_text.lower()).ratio()
        if score > best_score:
            best_score = score
            best_option = opt_text
            best_element = opt_element
    
    return best_option, best_element, best_score


def ask_gemini(question_text, options_text, is_multiple=False):
    """Запрос к ИИ с поддержкой multiple choice"""
    if is_multiple:
        prompt = (
            "Ты помогаешь с учебным пробным тестом для подготовки студентов.\n"
            "Используй ТОЛЬКО варианты из списка. Может быть несколько правильных ответов.\n"
            f"Вопрос:\n{question_text}\n\n"
            f"Варианты ответов:\n{options_text}\n\n"
            "Верни ТОЛЬКО правильные варианты из списка, каждый с новой строки, "
            "в формате ровно как в списке: буква и точный текст варианта. "
            "Не перефразируй, не сокращай и не меняй слова. "
            "Без комментариев и пояснений."
        )
    else:
        prompt = (
            "Ты помогаешь с учебным пробным тестом для подготовки студентов.\n"
            "Используй ТОЛЬКО варианты из списка.\n"
            f"Вопрос:\n{question_text}\n\n"
            f"Варианты ответов:\n{options_text}\n\n"
            "Верни ТОЛЬКО один правильный вариант из списка "
            "в формате ровно как в списке: буква и точный текст варианта. "
            "Не перефразируй, не сокращай и не меняй слова. "
            "Без комментариев и пояснений."
        )
    try:
        answer_text, model_name = generate_gemini_content(
            get_gemini_model(),
            prompt,
            get_gemini_model_chain(),
        )
        if model_name:
            print(f"[HOTKEY] Модель ответила | {model_name}", flush=True)
        return answer_text
    except Exception as e:
        return f"Error: {e}"


def find_multiple_matches(ai_answers, options, threshold=0.95):
    """Matches AI-selected answers back to visible options with strict deduping."""
    threshold = max(threshold, 0.95)
    matches = []
    used_indexes = set()
    valid_letters = {
        get_option_letter(opt_text, index)
        for index, (opt_text, _) in enumerate(options)
    }

    for letter in extract_answer_letters(ai_answers, valid_letters):
        for index, (opt_text, opt_element) in enumerate(options):
            if index in used_indexes:
                continue
            if get_option_letter(opt_text, index) == letter:
                used_indexes.add(index)
                matches.append((opt_text, opt_element, 1.0))
                break

    answer_text = normalize_match_text(ai_answers)
    answer_chunks = extract_answer_chunks(ai_answers)
    for index, (opt_text, opt_element) in enumerate(options):
        if index in used_indexes:
            continue

        option_text = normalize_match_text(opt_text)
        if not option_text:
            continue

        score = option_match_score(option_text, answer_text, answer_chunks)
        if score >= threshold:
            used_indexes.add(index)
            matches.append((opt_text, opt_element, score))

    return matches


def normalize_answer_text(text):
    """Normalizes answer text for robust matching across Moodle markup variants."""
    text = re.sub(r"^[a-z]\.\s*", "", text.strip(), flags=re.IGNORECASE)
    text = text.replace("\n", " ").lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_match_text(text):
    """Normalizes text for strict answer-option matching."""
    text = normalize_answer_text(text)
    text = re.sub(r"[^\w\s]+", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_option_letter(option_text, index):
    """Returns the visible option letter, falling back to the option index."""
    match = re.match(r"\s*([a-z])\.\s*", str(option_text), flags=re.IGNORECASE)
    if match:
        return match.group(1).lower()
    return chr(97 + index)


def extract_answer_letters(ai_answers, valid_letters):
    """Extracts standalone answer letters only; words like paid are ignored."""
    letters = []
    seen = set()
    for match in re.finditer(r"(?<![A-Za-z])([A-Za-z])(?:[\.\)]|\b)(?![A-Za-z])", str(ai_answers)):
        letter = match.group(1).lower()
        if letter in valid_letters and letter not in seen:
            seen.add(letter)
            letters.append(letter)
    return letters


def extract_answer_chunks(ai_answers):
    """Splits AI output into candidate answer fragments."""
    chunks = []
    for chunk in re.split(r"[\n;,|]+", str(ai_answers)):
        normalized = normalize_match_text(chunk)
        if normalized:
            chunks.append(normalized)
    full_answer = normalize_match_text(ai_answers)
    if full_answer and full_answer not in chunks:
        chunks.append(full_answer)
    return chunks


def contains_phrase(haystack, needle):
    """Checks whether a normalized phrase appears as a whole phrase."""
    if not haystack or not needle:
        return False
    return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", haystack, flags=re.UNICODE) is not None


def text_ngrams(text, size=3):
    """Builds small character segments for strict segment coverage."""
    compact = re.sub(r"\s+", " ", text).strip()
    if not compact:
        return set()
    if len(compact) <= size:
        return {compact}
    return {compact[index:index + size] for index in range(len(compact) - size + 1)}


def option_match_score(option_text, answer_text, answer_chunks):
    """Scores how confidently an AI answer maps to one visible option."""
    if contains_phrase(answer_text, option_text):
        return 1.0

    best_score = 0.0
    option_grams = text_ngrams(option_text)
    for chunk in answer_chunks:
        best_score = max(best_score, SequenceMatcher(None, chunk, option_text).ratio())
        chunk_grams = text_ngrams(chunk)
        if option_grams and chunk_grams:
            best_score = max(best_score, len(option_grams & chunk_grams) / len(option_grams))
    return best_score


def get_correct_answers(db_entry):
    """Returns correct answers as a list; supports old and new DB formats."""
    if isinstance(db_entry.get("correct_answers"), list):
        return [str(answer).strip() for answer in db_entry["correct_answers"] if str(answer).strip()]

    correct_answer = db_entry.get("correct_answer", "")
    if isinstance(correct_answer, list):
        return [str(answer).strip() for answer in correct_answer if str(answer).strip()]
    if str(correct_answer).strip():
        return [str(correct_answer).strip()]
    return []


def find_answer_matches(correct_answers, options, threshold=0.70):
    """Matches one or many DB answers to visible answer options without duplicates."""
    matches = []
    used_indexes = set()

    for correct_answer in correct_answers:
        target = normalize_answer_text(correct_answer)
        best_index = None
        best_option = None
        best_element = None
        best_score = 0

        for index, (opt_text, opt_element) in enumerate(options):
            if index in used_indexes:
                continue

            score = SequenceMatcher(None, target, normalize_answer_text(opt_text)).ratio()
            if score > best_score:
                best_index = index
                best_option = opt_text
                best_element = opt_element
                best_score = score

        if best_element is not None and best_score >= threshold:
            used_indexes.add(best_index)
            matches.append((best_option, best_element, best_score))

    return matches


def detect_question_type(q_block):
    """Определяет тип вопроса: single или multiple choice"""
    try:
        checkboxes = q_block.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
        return 'multiple' if checkboxes else 'single'
    except:
        return 'single'


def ask_gemini_with_html(html_content):
    """HTML-fallback — отдаём ИИ сырой HTML если парсинг не сработал"""
    prompt = f"""Вот HTML блока с вопросом из теста:
{html_content[:4000]}

Найди текст вопроса и определи правильный ответ.
Верни ТОЛЬКО текст правильного варианта ответа, без пояснений."""
    try:
        response = get_gemini_model().generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Error: {e}"


def blink_dot(driver, color="#2ecc40"):
    """Visible browser signals are disabled; cursor hints are the only feedback."""
    return None


def click_answer(driver, element):
    """Кликает на ответ (находит radio/checkbox внутри и кликает)"""
    try:
        # Ищем input внутри элемента
        inputs = element.find_elements(By.CSS_SELECTOR, "input[type='radio'], input[type='checkbox']")
        if inputs:
            inputs[0].click()
            return True
        # Если input не найден, кликаем на сам элемент
        element.click()
        return True
    except Exception as e:
        print(f"   ⚠️ Не удалось кликнуть: {e}")
        return False


def click_next_page(driver):
    """Нажимает кнопку 'następna strona' (следующая страница)"""
    try:
        # Ищем кнопку по разным признакам
        selectors = [
            "input[value*='następna']",
            "input[value*='Następna']",
            "button:contains('następna')",
            "input[name='next']",
            ".submitbtns input[type='submit']",
        ]
        for sel in selectors:
            try:
                buttons = driver.find_elements(By.CSS_SELECTOR, sel)
                for btn in buttons:
                    if 'następna' in btn.get_attribute('value').lower() if btn.get_attribute('value') else False:
                        btn.click()
                        return True
            except:
                continue
        
        # Fallback: ищем по XPath с текстом
        buttons = driver.find_elements(By.XPATH, "//input[contains(@value, 'następna') or contains(@value, 'Następna')]")
        if buttons:
            buttons[0].click()
            return True
            
        print("   ⚠️ Кнопка 'następna strona' не найдена")
        return False
    except Exception as e:
        print(f"   ⚠️ Ошибка перехода: {e}")
        return False


def check_finish_button(driver):
    """Проверяет наличие кнопки 'zakończ podejście' (завершить попытку)"""
    try:
        buttons = driver.find_elements(By.XPATH, 
            "//input[contains(@value, 'zakończ') or contains(@value, 'Zakończ')]"
            " | //button[contains(text(), 'zakończ') or contains(text(), 'Zakończ')]")
        return len(buttons) > 0
    except:
        return False


def click_check_button(driver):
    """Нажимает кнопку 'Sprawdź' (проверить ответ)"""
    try:
        buttons = driver.find_elements(By.XPATH, 
            "//input[contains(@value, 'Sprawdź') or contains(@value, 'sprawdź')]"
            " | //button[contains(text(), 'Sprawdź') or contains(text(), 'sprawdź')]")
        if buttons:
            buttons[0].click()
            print("   ✓ Нажал 'Sprawdź'")
            return True
        print("   ⚠️ Кнопка 'Sprawdź' не найдена")
        return False
    except Exception as e:
        print(f"   ⚠️ Ошибка 'Sprawdź': {e}")
        return False


# --- ФУНКЦИИ ДЛЯ РЕЖИМА COLLECTOR ---

DB_CORRECT = "correct_answers.json"
DB_WRONG = "wrong_answers.json"


def get_score(driver):
    """Читает баллы со страницы (0 или 1) — для режима Collector"""
    try:
        # Ищем текст с баллами: "Punkty: 0,00 z 1,00" или "Punkty: 1,00 z 1,00"
        grade_elements = driver.find_elements(By.CSS_SELECTOR, ".grade, [class*='grade']")
        for el in grade_elements:
            text = el.text
            # Формат: "Punkty: X,XX z 1,00"
            if "1,00 z 1,00" in text or "1.00 z 1.00" in text:
                return 1
            if "0,00 z 1,00" in text or "0.00 z 1.00" in text:
                return 0
        
        # Fallback: ищем по состоянию
        state_els = driver.find_elements(By.CSS_SELECTOR, ".state")
        for el in state_els:
            text = el.text.lower()
            if "poprawna" in text or "correct" in text:
                return 1
            if "niepoprawna" in text or "incorrect" in text:
                return 0
            
        return None
    except:
        return None


def extract_question_data(driver, q_block, page_num):
    """Извлекает данные вопроса"""
    try:
        # Текст вопроса
        q_text_el = q_block.find_elements(By.CSS_SELECTOR, ".qtext, .question-text, p")
        q_text = q_text_el[0].text.strip() if q_text_el else ""
        
        # Все варианты ответов
        ans_elements = q_block.find_elements(By.CSS_SELECTOR, 
            ".answer div.r0, .answer div.r1, .answer label, [class*='answer'] label")
        options = [el.text.strip() for el in ans_elements if el.text.strip()]
        
        # Выбранный ответ (отмеченный radio/checkbox)
        selected = q_block.find_elements(By.CSS_SELECTOR, 
            "input[type='radio']:checked, input[type='checkbox']:checked")
        selected_answer = ""
        if selected:
            # Ищем label для выбранного input
            input_id = selected[0].get_attribute("id")
            label = q_block.find_elements(By.CSS_SELECTOR, f"label[for='{input_id}']")
            if label:
                selected_answer = label[0].text.strip()
            else:
                # Fallback: берём родительский элемент
                parent = selected[0].find_element(By.XPATH, "./..")
                selected_answer = parent.text.strip()
        
        return {
            "page": page_num,
            "question": q_text,
            "options": options,
            "selected": selected_answer
        }
    except Exception as e:
        return {"page": page_num, "error": str(e)}


def save_to_db(data, is_correct):
    """Сохраняет в соответствующую базу"""
    filename = DB_CORRECT if is_correct else DB_WRONG
    
    # Загружаем существующую базу
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            db = json.load(f)
    else:
        db = []
    
    # Добавляем запись
    db.append(data)
    
    # Сохраняем
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    
    status = "CORRECT" if is_correct else "WRONG"
    print(f"   [{status}] Сохранено в {filename}")


def click_next_review(driver):
    """Переход на следующую страницу в режиме review (Collector) — ссылка вместо кнопки"""
    try:
        # Ищем ссылку "Następna strona" по классу
        links = driver.find_elements(By.CSS_SELECTOR, "a.mod_quiz-next-nav, a[class*='next-nav']")
        if links:
            # Используем JS click чтобы избежать "element not interactable"
            driver.execute_script("arguments[0].click();", links[0])
            print("   [->] Следующая страница")
            return True
        
        # Fallback: по тексту
        links = driver.find_elements(By.XPATH, "//a[contains(text(), 'Następna') or contains(text(), 'następna')]")
        if links:
            driver.execute_script("arguments[0].click();", links[0])
            print("   [->] Следующая страница")
            return True
        
        print("   [!] Ссылка 'Następna strona' не найдена")
        return False
    except Exception as e:
        print(f"   [!] Ошибка навигации: {e}")
        return False


def load_answer_database(filename):
    """Loads the local JSON answer database used by DB/browser UI modes."""
    if not os.path.exists(filename):
        return []

    with open(filename, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError(f"{filename} должен содержать JSON-массив")
    return data


def clear_browser_hints(driver):
    """Removes browser-only cursor hints without touching selected answers."""
    driver.execute_script("""
        document.querySelectorAll('[data-quiz-bot-hint="1"]').forEach(function(el) {
            el.style.cursor = el.dataset.quizBotOldCursor || '';
            delete el.dataset.quizBotOldCursor;
            delete el.dataset.quizBotHint;
        });
    """)


def mark_browser_hint(driver, element):
    """Marks an answer in the page by cursor only."""
    driver.execute_script("""
        if (!arguments[0].dataset.quizBotHint) {
            arguments[0].dataset.quizBotOldCursor = arguments[0].style.cursor || '';
        }
        arguments[0].dataset.quizBotHint = '1';
        arguments[0].style.cursor = 'pointer';
    """, element)


def set_browser_ui_status(driver, text, tone="idle"):
    """Keeps old status calls harmless when the visible browser UI is disabled."""
    try:
        driver.execute_script("""
            if (window.__quizBotSetStatus) {
                window.__quizBotSetStatus(arguments[0], arguments[1]);
            }
        """, text, tone)
    except Exception:
        pass


def apply_db_hints_to_page(driver, answer_db):
    """Highlights DB matches on the current browser page using cursor hints."""
    clear_browser_hints(driver)
    questions, _ = find_elements_by_selectors(driver, QUESTION_SELECTORS)

    stats = {
        "questions": len(questions),
        "matched_questions": 0,
        "matched_answers": 0,
        "needed_answers": 0,
    }

    for q_block in questions:
        q_text_elements, _ = find_elements_by_selectors(q_block, QUESTION_TEXT_SELECTORS, find_all=False)
        q_text = q_text_elements[0].text.strip() if q_text_elements else ""
        if not q_text:
            continue

        best_match = None
        best_score = 0
        for db_entry in answer_db:
            score = SequenceMatcher(None, q_text.lower(), db_entry["question"].lower()).ratio()
            if score > best_score:
                best_score = score
                best_match = db_entry

        if not best_match or best_score <= 0.6:
            continue

        correct_answers = get_correct_answers(best_match)
        stats["needed_answers"] += len(correct_answers)
        ans_elements, _ = find_elements_by_selectors(q_block, ANSWER_SELECTORS)
        options = [(el.text.strip(), el) for el in ans_elements if el.text.strip()]
        matches = find_answer_matches(correct_answers, options, threshold=0.95)

        if correct_answers and len(matches) == len(correct_answers):
            stats["matched_questions"] += 1
            stats["matched_answers"] += len(matches)
            for _, element, _ in matches:
                mark_browser_hint(driver, element)

    if stats["matched_answers"]:
        blink_dot(driver)
    return stats


def choose_visible_question_block(driver, questions):
    """Returns the question block that is currently most visible in the viewport."""
    best_question = None
    best_score = None

    for index, question in enumerate(questions):
        try:
            score = driver.execute_script("""
                const rect = arguments[0].getBoundingClientRect();
                const viewportHeight = window.innerHeight || document.documentElement.clientHeight;
                const visibleTop = Math.max(rect.top, 0);
                const visibleBottom = Math.min(rect.bottom, viewportHeight);
                const visibleHeight = Math.max(0, visibleBottom - visibleTop);
                if (visibleHeight <= 0) return null;
                return {
                    visibleHeight,
                    distanceFromTop: Math.abs(Math.max(rect.top, 0)),
                    index: arguments[1],
                };
            """, question, index)
        except Exception:
            continue

        if not score:
            continue

        candidate = (-score["visibleHeight"], score["distanceFromTop"], score["index"])
        if best_score is None or candidate < best_score:
            best_score = candidate
            best_question = question

    return best_question or (questions[0] if questions else None)


def extract_question_options(q_block):
    """Extracts question text, visible option texts and multiple-choice shape."""
    q_text_elements, _ = find_elements_by_selectors(q_block, QUESTION_TEXT_SELECTORS, find_all=False)
    q_text = q_text_elements[0].text.strip() if q_text_elements else ""
    ans_elements, _ = find_elements_by_selectors(q_block, ANSWER_SELECTORS)
    options = [(el.text.strip(), el) for el in ans_elements if el.text.strip()]
    return q_text, options, detect_question_type(q_block) == "multiple"


def compact_log_text(text):
    """Keeps terminal hotkey logs readable on one line."""
    return re.sub(r"\s+", " ", str(text)).strip()


def get_question_number(q_block):
    """Extracts a readable question number from Moodle-like markup."""
    try:
        qno_elements = q_block.find_elements(By.CSS_SELECTOR, ".qno")
        if qno_elements:
            qno = compact_log_text(qno_elements[0].text)
            if qno:
                return qno

        block_id = q_block.get_attribute("id") or ""
        match = re.search(r"(\d+)", block_id)
        if match:
            return match.group(1)
    except Exception:
        pass
    return "?"


def format_options_for_log(options):
    """Formats visible answer options for one-line terminal logs."""
    parts = []
    for index, (text, _) in enumerate(options, start=1):
        cleaned = compact_log_text(text)
        if cleaned:
            parts.append(f"{index}. {cleaned}")
    return " | ".join(parts)


def format_answers_for_log(answer_texts):
    """Formats matched answer texts without changing browser UI."""
    cleaned_answers = [compact_log_text(text) for text in answer_texts if compact_log_text(text)]
    return " | ".join(cleaned_answers) if cleaned_answers else "не сопоставлен"


def apply_ai_hint_to_visible_question(driver):
    """Asks Gemini for the visible question and marks matched answers by cursor only."""
    clear_browser_hints(driver)
    questions, _ = find_elements_by_selectors(driver, QUESTION_SELECTORS)
    q_block = choose_visible_question_block(driver, questions)
    if not q_block:
        return {"questions": 0, "matched_answers": 0, "status": "no_question"}

    q_text, options, is_multiple = extract_question_options(q_block)
    if not q_text or not options:
        return {"questions": len(questions), "matched_answers": 0, "status": "parse_error"}

    question_number = get_question_number(q_block)
    print(
        f"[HOTKEY] Принял запрос | вопрос {question_number} | "
        f"{compact_log_text(q_text)} | варианты: {format_options_for_log(options)}",
        flush=True,
    )

    options_str = "\n".join([text for text, _ in options])
    print(f"[HOTKEY] Отдал Gemini | вопрос {question_number}", flush=True)
    started_at = time.perf_counter()
    ai_answer = ask_gemini(q_text, options_str, is_multiple=is_multiple)
    elapsed_seconds = time.perf_counter() - started_at

    if ai_answer.startswith("Error:"):
        print(
            f"[HOTKEY] Gemini ответ | вопрос {question_number} | "
            f"время {elapsed_seconds:.2f}s | ошибка: {compact_log_text(ai_answer)}",
            flush=True,
        )
        return {
            "questions": len(questions),
            "matched_answers": 0,
            "question_number": question_number,
            "elapsed_seconds": elapsed_seconds,
            "status": "api_error",
        }

    if is_multiple:
        matches = find_multiple_matches(ai_answer, options)
    else:
        _, element, score = find_best_match(ai_answer, options)
        matches = [(ai_answer, element, score)] if element and score > 0.4 else []

    matched_texts = [text for text, _, _ in matches]
    print(
        f"[HOTKEY] Gemini ответ | вопрос {question_number} | "
        f"время {elapsed_seconds:.2f}s | ответ: {compact_log_text(ai_answer)}",
        flush=True,
    )

    for _, element, _ in matches:
        mark_browser_hint(driver, element)

    print(
        f"[HOTKEY] Итог | вопрос {question_number} | "
        f"время обработки {elapsed_seconds:.2f}s | точный вариант ответа: {format_answers_for_log(matched_texts)}",
        flush=True,
    )

    return {
        "questions": len(questions),
        "matched_answers": len(matches),
        "question_number": question_number,
        "matched_texts": matched_texts,
        "elapsed_seconds": elapsed_seconds,
        "status": "ok" if matches else "no_match",
    }


def install_browser_ui(driver, db_loaded=True):
    """Installs the invisible Right Shift listener without adding browser UI."""
    driver.execute_script("""
        if (!document.body) {
            return false;
        }

        window.__quizBotQueue = window.__quizBotQueue || [];
        window.__quizBotSetStatus = function() {};

        var legacyHost = document.getElementById('__quiz_bot_host');
        if (legacyHost) {
            legacyHost.remove();
        }

        if (!window.__quizBotKeyListenerInstalled) {
            document.addEventListener('keydown', function(event) {
                var isRightShift = event.code === 'ShiftRight' ||
                    (event.key === 'Shift' && event.location === 2);
                if (isRightShift && !event.repeat) {
                    event.preventDefault();
                    window.__quizBotQueue.push('hint');
                }
                if (event.key === 'Escape') {
                    window.__quizBotQueue.push('stop');
                }
            }, true);
            window.__quizBotKeyListenerInstalled = true;
        }

        return true;
    """)


def collect_browser_ui_commands(driver):
    """Installs hotkeys in all scriptable tabs and returns queued commands per tab."""
    commands_by_handle = []
    try:
        original_handle = driver.current_window_handle
    except Exception:
        original_handle = None

    for handle in list(driver.window_handles):
        try:
            driver.switch_to.window(handle)
            if not is_scriptable_browser_url(driver.current_url):
                continue
            install_browser_ui(driver)
            commands = driver.execute_script("""
                if (!window.__quizBotQueue) return [];
                return window.__quizBotQueue.splice(0, window.__quizBotQueue.length);
            """)
        except Exception:
            continue

        if commands:
            commands_by_handle.append((handle, commands))

    if original_handle in list(driver.window_handles):
        try:
            driver.switch_to.window(original_handle)
        except Exception:
            pass

    return commands_by_handle


def run_browser_ui(driver):
    """Runs a browser-first Gemini hint mode controlled from the page itself."""
    if not ensure_ai_ready():
        return

    print("\n[BROWSER HOTKEY]")
    print("Управление в браузере: правый Shift. ESC — выход. На странице ничего не рисуется.")

    while True:
        try:
            commands_by_handle = collect_browser_ui_commands(driver)

            for handle, commands in commands_by_handle:
                try:
                    driver.switch_to.window(handle)
                except Exception:
                    continue

                for command in commands:
                    if command == "stop":
                        clear_browser_hints(driver)
                        set_browser_ui_status(driver, "Stopped", "idle")
                        return

                    if command == "clear":
                        clear_browser_hints(driver)
                        set_browser_ui_status(driver, "Clear", "idle")
                        continue

                    if command == "hint":
                        set_browser_ui_status(driver, "Scan", "busy")
                        stats = apply_ai_hint_to_visible_question(driver)
                        if stats["questions"] == 0:
                            set_browser_ui_status(driver, "No question", "warn")
                            print("[BROWSER HOTKEY] Вопрос не найден")
                        elif stats["matched_answers"] == 0:
                            set_browser_ui_status(driver, "No match", "warn")
                            print(f'[BROWSER HOTKEY] Ответ получен, совпадений: 0 ({stats["status"]})')
                        else:
                            set_browser_ui_status(
                                driver,
                                f'{stats["matched_answers"]} ok',
                                "ok",
                            )
                            print(f'[BROWSER HOTKEY] Курсор изменён у вариантов: {stats["matched_answers"]}')

            time.sleep(0.15)
        except KeyboardInterrupt:
            return
        except StaleElementReferenceException:
            clear_browser_hints(driver)
            time.sleep(0.15)
            continue
        except Exception as exc:
            print(f"[BROWSER HOTKEY] Остановлено: {exc}")
            return


def main():
    print("Подключаюсь к Chrome...")

    try:
        driver = connect_to_chrome()
        print("✅ Успешно! Браузер под контролем.")
        switch_to_preferred_tab(driver)
    except Exception as e:
        print("❌ Ошибка подключения. Убедись, что Chrome запущен через терминал.")
        print(f"   Детали: {e}")
        return

    env_mode = os.getenv("BOT_MODE", "").strip().lower()
    legacy_mode_requested = "--legacy-menu" in sys.argv[1:] or env_mode in {"0", "1", "2", "3", "4", "5", "6"}
    browser_ui_requested = (
        "--browser-ui" in sys.argv[1:]
        or "--ui" in sys.argv[1:]
        or env_mode in {"", "7", "ui", "browser-ui", "browser_ui", "hotkey", "browser-hotkey"}
    )

    if browser_ui_requested and not legacy_mode_requested:
        mode = "7"
    elif env_mode in {"0", "1", "2", "3", "4", "5", "6"}:
        mode = env_mode
    else:
        print("\n--- БОТ V2 ---")
        print("Выбери режим:")
        print(f"[0] DB-Manual — {trigger_name()} для подсказок ИЗ БАЗЫ (без AI)")
        print(f"[1] Manual    — {trigger_name()} для AI-подсказок")
        print("[2] Auto+AI   — решает тест автоматически")
        print("[3] Clicker   — Sprawdź + Następna (без ответов)")
        print("[4] Collector — сбор ответов из review")
        print("[5] AI+Log    — решает + пишет в marketing/all_questions.json")
        print("[6] SpeedRun  — быстрый кликер по JSON-базе")
        print("[7] Browser Hotkey — подсказки курсором по правому Shift")

        mode = input("> ").strip()

    if mode in {"1", "2", "5"} and not ensure_ai_ready():
        print("AI-режим не запущен. Для локальной базы используй режим [0] или [6].")
        return
    
    if mode == "2":
        print("\n[AI] АВТО-РЕЖИМ")
        print("Бот будет решать тест автоматически до кнопки 'zakończ podejście'")
        print("Нажми ENTER чтобы начать...")
        input()
    elif mode == "3":
        print("\n[CLICKER] АВТО-КЛИКЕР")
        print("Только нажатие Sprawdź + Następna strona (ответы выбираешь сам)")
        print("Нажми ENTER чтобы начать...")
        input()
    elif mode == "4":
        print("\n[COLLECTOR] СБОР ОТВЕТОВ")
        print("Читает баллы (0/1) и сохраняет в JSON-базы")
        print(f"  correct_answers.json — верные ответы")
        print(f"  wrong_answers.json   — неверные ответы")
        print("Нажми ENTER чтобы начать...")
        input()
    elif mode == "5":
        print("\n[AI+LOG] АВТО-РЕЖИМ С ЗАПИСЬЮ")
        print("Решает тест + записывает ВСЕ вопросы в marketing/all_questions.json")
        print("Нажми ENTER чтобы начать...")
        input()
    elif mode == "6":
        print("\n[SPEEDRUN] БЫСТРЫЙ КЛИКЕР")
        print("Использует готовые ответы из JSON-базы")
        print("БЕЗ API — максимальная скорость!")
        print("Нажми ENTER чтобы начать...")
        input()
    elif mode == "0":
        print("\n[DB-MANUAL] РУЧНОЙ РЕЖИМ С БАЗОЙ")
        print("Подсказки из JSON-базы (без API)")
        if BOT_TRIGGER == "keyboard":
            print("[ПРАВЫЙ SHIFT] — подсказка | [ESC] — выход\n")
        else:
            print("[ENTER] — подсказка | [q/esc] — выход\n")
    elif mode == "7":
        pass
    else:
        print("\n[MANUAL] РУЧНОЙ РЕЖИМ (AI)")
        if BOT_TRIGGER == "keyboard":
            print("[ПРАВЫЙ SHIFT] — решить вопросы | [ESC] — выход\n")
        else:
            print("[ENTER] — решить вопросы | [q/esc] — выход\n")

    def wait_for_key():
        if BOT_TRIGGER != "keyboard":
            value = input("Нажми ENTER для подсказки или введи q/esc для выхода: ").strip().lower()
            if value in {"q", "quit", "exit", "esc"}:
                return "esc"
            return "shift"

        from pynput import keyboard

        result = {'key': None}
        
        def on_press(key):
            if key == keyboard.Key.shift_r:
                result['key'] = 'shift'
                return False
            elif key == keyboard.Key.esc:
                result['key'] = 'esc'
                return False
        
        with keyboard.Listener(on_press=on_press) as listener:
            listener.join()
        
        return result['key']

    def process_page(driver, auto_click=False):
        """Обрабатывает все вопросы на текущей странице"""
        if not auto_click:
            clear_browser_hints(driver)

        questions, used_q_selector = find_elements_by_selectors(driver, QUESTION_SELECTORS)
        
        if not questions:
            print("⚠️ Вопросы не найдены. Пробую HTML-fallback...")
            html = driver.find_element(By.TAG_NAME, "body").get_attribute("innerHTML")
            ai_answer = ask_gemini_with_html(html)
            print(f"   🤖 Ответ ИИ (HTML): {ai_answer}")
            blink_dot(driver, "#ff9500")
            return False

        print(f"Найдено вопросов: {len(questions)} (селектор: {used_q_selector})")

        for i, q_block in enumerate(questions):
            try:
                q_text_elements, _ = find_elements_by_selectors(q_block, QUESTION_TEXT_SELECTORS, find_all=False)
                q_text = q_text_elements[0].text.strip() if q_text_elements else ""
                
                ans_elements, _ = find_elements_by_selectors(q_block, ANSWER_SELECTORS)
                options = [(el.text.strip(), el) for el in ans_elements if el.text.strip()]
                
                if not q_text or not options:
                    print(f"\n[{i+1}] Парсинг не удался → HTML-fallback")
                    html = q_block.get_attribute("outerHTML")
                    ai_answer = ask_gemini_with_html(html)
                    print(f"   🤖 Ответ ИИ (HTML): {ai_answer}")
                    blink_dot(driver, "#ff9500")
                    continue

                options_str = "\n".join([opt[0] for opt in options])
                print(f"\n[{i+1}] Вопрос: {q_text[:50]}...")
                
                q_type = detect_question_type(q_block)
                is_multiple = (q_type == 'multiple')
                
                if is_multiple:
                    print(f"   📋 Тип: MULTIPLE CHOICE")
                
                ai_answer = ask_gemini(q_text, options_str, is_multiple=is_multiple)
                print(f"   🤖 Ответ ИИ: {ai_answer}")
                blink_dot(driver)

                if is_multiple:
                    matches = find_multiple_matches(ai_answer, options)
                    if matches:
                        for text, element, score in matches:
                            if auto_click:
                                click_answer(driver, element)
                                print(f"   ✓ Кликнул: {text[:30]}...")
                            else:
                                mark_browser_hint(driver, element)
                        print(f"   ✓ Найдено {len(matches)} ответов")
                    else:
                        print(f"   ⚠️ Совпадения не найдены")
                else:
                    best_text, best_element, score = find_best_match(ai_answer, options)
                    
                    if best_element and score > 0.4:
                        if auto_click:
                            click_answer(driver, best_element)
                            print(f"   ✓ Кликнул (score: {score:.2f})")
                        else:
                            mark_browser_hint(driver, best_element)
                            print(f"   ✓ Найдено (score: {score:.2f})")
                    else:
                        print(f"   ⚠️ Низкий score ({score:.2f}), не выбираю")
                        
            except Exception as inner_e:
                print(f"   Ошибка вопроса {i+1}: {inner_e}")
        
        return True

    # РЕЖИМ 7: BROWSER UI
    if mode == "7":
        run_browser_ui(driver)

    # РЕЖИМ 2: АВТО-РЕЖИМ (AI)
    elif mode == "2":
        page_num = 1
        while True:
            print(f"\n{'='*40}")
            print(f"📄 СТРАНИЦА {page_num}")
            print('='*40)
            
            # Проверяем кнопку завершения
            if check_finish_button(driver):
                print("\n🏁 Найдена кнопка 'zakończ podejście'!")
                print("Тест завершён. Завершаю авто-режим.")
                break
            
            # Обрабатываем страницу
            process_page(driver, auto_click=True)
            
            # Нажимаем "Sprawdź" (проверить)
            time.sleep(0.5)
            click_check_button(driver)
            time.sleep(1)  # Ждём результат проверки
            
            # Переходим на следующую страницу
            time.sleep(0.5)
            if not click_next_page(driver):
                print("Не удалось перейти дальше. Останавливаюсь.")
                break
            
            time.sleep(1.5)  # Ждём загрузки
            page_num += 1
        
        print("\n✅ АВТО-РЕЖИМ ЗАВЕРШЁН")
    
    # РЕЖИМ 3: АВТО-КЛИКЕР (только Sprawdź + Następna)
    elif mode == "3":
        page_num = 1
        while True:
            print(f"\n{'='*40}")
            print(f"📄 СТРАНИЦА {page_num}")
            print('='*40)
            
            if check_finish_button(driver):
                print("\n🏁 Найдена кнопка 'zakończ podejście'!")
                break
            
            # Просто нажимаем Sprawdź + Następna (без AI)
            time.sleep(0.5)
            click_check_button(driver)
            time.sleep(1)
            
            if not click_next_page(driver):
                print("Не удалось перейти дальше. Останавливаюсь.")
                break
            
            time.sleep(1.5)
            page_num += 1
        
        print("\n[OK] АВТО-КЛИКЕР ЗАВЕРШЁН")
    
    # РЕЖИМ 4: COLLECTOR
    elif mode == "4":
        page_num = 1
        correct_count = 0
        wrong_count = 0
        
        while True:
            print(f"\n{'='*40}")
            print(f"[{page_num}] Сбор данных...")
            print('='*40)
            
            if check_finish_button(driver):
                print("\n[END] Найдена кнопка 'zakończ podejście'!")
                break
            
            # Ищем блок вопроса
            questions, _ = find_elements_by_selectors(driver, QUESTION_SELECTORS)
            
            if questions:
                q_block = questions[0]
                
                # Читаем баллы
                score = get_score(driver)
                
                if score is not None:
                    # Извлекаем данные
                    data = extract_question_data(driver, q_block, page_num)
                    
                    # Сохраняем в нужную базу
                    save_to_db(data, is_correct=(score == 1))
                    
                    if score == 1:
                        correct_count += 1
                    else:
                        wrong_count += 1
                else:
                    print("   [?] Не удалось определить балл")
            else:
                print("   [?] Вопрос не найден на странице")
            
            # Переходим дальше
            time.sleep(0.5)
            if not click_next_review(driver):
                print("Конец. Останавливаюсь.")
                break
            
            time.sleep(1)
            page_num += 1
        
        print(f"\n[OK] COLLECTOR ЗАВЕРШЁН")
        print(f"    Верных:    {correct_count}")
        print(f"    Неверных:  {wrong_count}")
    
    # РЕЖИМ 5: AI + LOG
    elif mode == "5":
        DB_ALL = os.getenv("AI_LOG_FILE", "marketing/all_questions.json")
        os.makedirs(os.path.dirname(DB_ALL) or ".", exist_ok=True)
        page_num = 1
        saved_count = 0
        
        while True:
            print(f"\n{'='*40}")
            print(f"[{page_num}] AI + Запись")
            print('='*40)
            
            if check_finish_button(driver):
                print("\n[END] Тест завершён!")
                break
            
            # Ищем вопросы
            questions, used_q_selector = find_elements_by_selectors(driver, QUESTION_SELECTORS)
            
            if questions:
                for i, q_block in enumerate(questions):
                    try:
                        # Извлекаем данные
                        q_text_elements, _ = find_elements_by_selectors(q_block, QUESTION_TEXT_SELECTORS, find_all=False)
                        q_text = q_text_elements[0].text.strip() if q_text_elements else ""
                        
                        ans_elements, _ = find_elements_by_selectors(q_block, ANSWER_SELECTORS)
                        options = [(el.text.strip(), el) for el in ans_elements if el.text.strip()]
                        options_text = [opt[0] for opt in options]
                        options_str = "\n".join(options_text)
                        
                        if q_text and options:
                            # Спрашиваем AI
                            q_type = detect_question_type(q_block)
                            is_multiple = (q_type == 'multiple')
                            ai_answer = ask_gemini(q_text, options_str, is_multiple=is_multiple)
                            print(f"   Q: {q_text[:40]}...")
                            print(f"   AI: {ai_answer[:50]}...")

                            if ai_answer.startswith("Error:"):
                                print("   [SKIP] AI вернул ошибку, запись не сохраняю")
                                continue
                            
                            # Кликаем ответ
                            if is_multiple:
                                matches = find_multiple_matches(ai_answer, options)
                                for _, element, _ in matches:
                                    click_answer(driver, element)
                            else:
                                _, best_element, score = find_best_match(ai_answer, options)
                                if best_element and score > 0.4:
                                    click_answer(driver, best_element)
                            
                            # Записываем в базу
                            entry = {
                                "page": page_num,
                                "question": q_text,
                                "options": options_text,
                                "ai_answer": ai_answer
                            }
                            
                            if os.path.exists(DB_ALL):
                                with open(DB_ALL, "r", encoding="utf-8") as f:
                                    db = json.load(f)
                            else:
                                db = []
                            db.append(entry)
                            with open(DB_ALL, "w", encoding="utf-8") as f:
                                json.dump(db, f, ensure_ascii=False, indent=2)
                            
                            saved_count += 1
                            print(f"   [SAVED] -> {DB_ALL}")
                            
                    except Exception as e:
                        print(f"   Ошибка: {e}")
            
            # Sprawdź + następna
            time.sleep(0.5)
            click_check_button(driver)
            time.sleep(1)
            
            if not click_next_page(driver):
                print("Конец страниц.")
                break
            
            time.sleep(1.5)
            page_num += 1
        
        print(f"\n[OK] AI+LOG ЗАВЕРШЁН")
        print(f"    Записано вопросов: {saved_count}")
    
    # РЕЖИМ 6: SPEEDRUN
    elif mode == "6":
        DB_ANSWERS = os.getenv("ANSWER_DATABASE", "answer_database.json")
        
        # Загружаем базу ответов
        if not os.path.exists(DB_ANSWERS):
            print(f"[!] Файл {DB_ANSWERS} не найден!")
            return
        
        with open(DB_ANSWERS, "r", encoding="utf-8") as f:
            answer_db = json.load(f)
        print(f"[OK] Загружено {len(answer_db)} ответов из базы")
        
        page_num = 1
        matched = 0
        processed = 0
        
        while True:
            print(f"\n[{page_num}] SpeedRun...")
            
            if check_finish_button(driver):
                print("\n[END] Тест завершён!")
                break
            
            # Ищем вопросы на странице
            questions, _ = find_elements_by_selectors(driver, QUESTION_SELECTORS)
            
            if questions:
                print(f"   Найдено вопросов: {len(questions)}")

                for q_index, q_block in enumerate(questions, start=1):
                    # Получаем текст вопроса
                    q_text_elements, _ = find_elements_by_selectors(q_block, QUESTION_TEXT_SELECTORS, find_all=False)
                    q_text = q_text_elements[0].text.strip() if q_text_elements else ""
                    processed += 1
                    
                    # Ищем в базе по fuzzy match
                    best_match = None
                    best_score = 0
                    
                    for db_entry in answer_db:
                        score = SequenceMatcher(None, q_text.lower(), db_entry['question'].lower()).ratio()
                        if score > best_score:
                            best_score = score
                            best_match = db_entry
                    
                    if best_match and best_score > 0.6:
                        # Нашли вопрос в базе — ищем ответ
                        correct_answers = get_correct_answers(best_match)
                        
                        # Ищем этот ответ среди вариантов
                        ans_elements, _ = find_elements_by_selectors(q_block, ANSWER_SELECTORS)
                        options = [(el.text.strip(), el) for el in ans_elements if el.text.strip()]
                        
                        matches = find_answer_matches(correct_answers, options)

                        if correct_answers and len(matches) == len(correct_answers):
                            for _, element, _ in matches:
                                click_answer(driver, element)
                            matched += 1
                            scores = ", ".join([f"{score:.0%}" for _, _, score in matches])
                            print(f"   [{q_index}] [OK] Q:{best_score:.0%} A:[{scores}]")
                        else:
                            print(f"   [{q_index}] [?] Найдено ответов: {len(matches)}/{len(correct_answers)}")
                    else:
                        print(f"   [{q_index}] [?] Вопрос не найден в базе (score: {best_score:.0%})")
            
            # Sprawdź + następna
            time.sleep(0.3)
            click_check_button(driver)
            time.sleep(0.5)
            
            if not click_next_page(driver):
                print("Конец страниц.")
                break
            
            time.sleep(0.8)
            page_num += 1
        
        print(f"\n[OK] SPEEDRUN ЗАВЕРШЁН")
        print(f"    Найдено совпадений: {matched}/{processed}")
    
    # РЕЖИМ 0: DB-MANUAL (ручной режим с базой)
    elif mode == "0":
        DB_ANSWERS = os.getenv("ANSWER_DATABASE", "answer_database.json")
        
        # Загружаем базу
        if not os.path.exists(DB_ANSWERS):
            print(f"[!] Файл {DB_ANSWERS} не найден!")
            return
        
        with open(DB_ANSWERS, "r", encoding="utf-8") as f:
            answer_db = json.load(f)
        print(f"[OK] Загружено {len(answer_db)} ответов из базы\n")
        
        while True:
            print(f"Ожидаю [{trigger_name()}]...")
            key = wait_for_key()
            if key == 'esc': break
            
            try:
                clear_browser_hints(driver)

                # Ищем вопросы на странице
                questions, _ = find_elements_by_selectors(driver, QUESTION_SELECTORS)
                
                if not questions:
                    print("[?] Вопросы не найдены на странице")
                    continue
                
                print(f"Найдено вопросов: {len(questions)}")
                
                for i, q_block in enumerate(questions):
                    # Получаем текст вопроса
                    q_text_elements, _ = find_elements_by_selectors(q_block, QUESTION_TEXT_SELECTORS, find_all=False)
                    q_text = q_text_elements[0].text.strip() if q_text_elements else ""
                    
                    if not q_text:
                        continue
                    
                    # Ищем в базе
                    best_match = None
                    best_score = 0
                    
                    for db_entry in answer_db:
                        score = SequenceMatcher(None, q_text.lower(), db_entry['question'].lower()).ratio()
                        if score > best_score:
                            best_score = score
                            best_match = db_entry
                    
                    if best_match and best_score > 0.6:
                        correct_answers = get_correct_answers(best_match)
                        print(f"\n[{i+1}] {q_text[:40]}...")
                        
                        # Получаем варианты ответов
                        ans_elements, _ = find_elements_by_selectors(q_block, ANSWER_SELECTORS)
                        options = [(el.text.strip(), el) for el in ans_elements if el.text.strip()]
                        
                        matches = find_answer_matches(correct_answers, options, threshold=0.95)

                        if correct_answers and len(matches) == len(correct_answers):
                            for _, element, _ in matches:
                                mark_browser_hint(driver, element)
                            print(f"   ✓ Найдено: {len(matches)}")
                            blink_dot(driver)
                        else:
                            print(f"   [?] Найдено ответов: {len(matches)}/{len(correct_answers)}")
                    else:
                        print(f"\n[{i+1}] {q_text[:40]}...")
                        print(f"   [?] Не найдено в базе")
                        
            except Exception as e:
                print(f"Ошибка: {e}")
    
    # РЕЖИМ 1: MANUAL (AI)
    else:
        while True:
            print(f"Ожидаю [{trigger_name()}]...")
            key = wait_for_key()
            if key == 'esc': break
            
            try:
                process_page(driver, auto_click=False)
            except Exception as e:
                print(f"Глобальная ошибка: {e}")

if __name__ == "__main__":
    main()
