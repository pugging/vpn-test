import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bot1


class FakeSwitchTo:
    def __init__(self, driver):
        self.driver = driver

    def window(self, handle):
        self.driver.current = handle
        self.driver.switched.append(handle)


class FakeDriver:
    def __init__(self, urls, queues=None):
        self.urls = urls
        self.queues = {handle: list(items) for handle, items in (queues or {}).items()}
        self.current = next(iter(urls))
        self.switched = []
        self.installed = []
        self.switch_to = FakeSwitchTo(self)

    @property
    def window_handles(self):
        return list(self.urls)

    @property
    def current_window_handle(self):
        return self.current

    @property
    def current_url(self):
        return self.urls[self.current]

    def execute_script(self, script, *args):
        if "__quizBotQueue.splice" in script:
            commands = self.queues.get(self.current, [])
            self.queues[self.current] = []
            return commands

        if "__quizBotQueue" in script:
            self.installed.append(self.current)
            return True

        return None


def test_probable_test_url_matches_real_and_local_quizzes():
    assert bot1.is_probable_test_url("https://kampus.example.edu/mod/quiz/attempt.php?id=123")
    assert bot1.is_probable_test_url("file:///tmp/marketing/practice_test_21.html")
    assert not bot1.is_probable_test_url("https://example.com/profile")


def test_switch_to_preferred_tab_selects_test_tab_over_generic_http():
    driver = FakeDriver(
        {
            "home": "https://example.com/profile",
            "quiz": "https://kampus.example.edu/mod/quiz/attempt.php?id=123",
        }
    )

    selected = bot1.switch_to_preferred_tab(driver)

    assert selected == "quiz"
    assert driver.current == "quiz"


def test_collect_browser_ui_commands_scans_future_test_tab():
    driver = FakeDriver(
        {
            "home": "https://example.com/profile",
            "quiz": "https://kampus.example.edu/mod/quiz/attempt.php?id=123",
        },
        queues={"quiz": ["hint"]},
    )

    commands = bot1.collect_browser_ui_commands(driver)

    assert commands == [("quiz", ["hint"])]
    assert "quiz" in driver.installed


def test_chrome_debug_command_uses_remote_debugging_port():
    command = bot1.build_chrome_debug_command("Darwin", "127.0.0.1:9222")

    assert "--remote-debugging-port=9222" in command
    assert "--user-data-dir=" in command


if __name__ == "__main__":
    for test_name in sorted(name for name in globals() if name.startswith("test_")):
        globals()[test_name]()
