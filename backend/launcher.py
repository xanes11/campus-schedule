"""Окно управления локальными серверами «Кампуса» для Windows."""

import logging
import msvcrt
import os
import shutil
import socket
import subprocess
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from urllib.error import URLError
from urllib.request import urlopen

BACKEND = Path(__file__).resolve().parent
FRONTEND = BACKEND.parent / "frontend"
DATA = BACKEND / "data"
SITE = "http://127.0.0.1:5173/"
API = "http://127.0.0.1:8000"
LOG = DATA / "launcher.log"


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(0.12)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def matches(url, title):
    try:
        with urlopen(url, timeout=0.8) as response:
            return title in response.read().decode("utf-8")
    except (URLError, OSError, UnicodeError):
        return False


def ready():
    return matches(API + "/openapi.json", "Кампус — расписание занятий") and matches(
        SITE, "Расписание занятий · Кампус"
    )


class Campus:
    def __init__(self, window):
        self.window = window
        self.api = None
        self.worker = None
        self.vite = None
        self.stopping = False
        self.started = False
        self.deadline = time.monotonic() + 60
        window.title("Кампус — управление")
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self.stop)
        frame = ttk.Frame(window, padding=22)
        frame.grid()
        ttk.Label(frame, text="Кампус", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        self.status = ttk.Label(frame, text="Запускаем расписание…", wraplength=320)
        self.status.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 18))
        self.site_button = ttk.Button(frame, text="Открыть сайт", width=21,
                                      command=lambda: os.startfile(SITE), state="disabled")
        self.docs_button = ttk.Button(frame, text="Swagger API", width=21,
                                      command=lambda: os.startfile(API + "/docs"), state="disabled")
        self.site_button.grid(row=2, column=0, padx=(0, 5), ipady=4)
        self.docs_button.grid(row=2, column=1, padx=(5, 0), ipady=4)
        self.stop_button = ttk.Button(frame, text="Остановить и выйти", command=self.stop)
        self.stop_button.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0), ipady=4)
        window.after(50, self.start)

    def start(self):
        if self.stopping:
            return
        try:
            import uvicorn

            if listening(8000):
                if not matches(API + "/openapi.json", "Кампус — расписание занятий"):
                    raise RuntimeError("Порт 8000 занят другим приложением.")
            else:
                config = uvicorn.Config("app.main:app", host="127.0.0.1", port=8000,
                                        log_config=None, access_log=False)
                self.api = uvicorn.Server(config)
                self.worker = threading.Thread(target=self.api.run, daemon=True)
                self.worker.start()

            if listening(5173):
                if not matches(SITE, "Расписание занятий · Кампус"):
                    raise RuntimeError("Порт 5173 занят другим приложением.")
            else:
                node = shutil.which("node.exe")
                vite = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
                if not node or not vite.is_file():
                    raise RuntimeError("Проверьте установку Node.js и зависимостей frontend.")
                with LOG.open("ab") as output:
                    self.vite = subprocess.Popen(
                        [node, str(vite)], cwd=FRONTEND, stdout=output, stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
            self.check()
        except Exception as error:
            logging.exception("Ошибка запуска")
            self.fail(str(error))

    def check(self):
        if self.stopping:
            return
        if self.worker and not self.worker.is_alive():
            self.fail("Сервер FastAPI завершил работу.")
            return
        if self.vite and self.vite.poll() is not None:
            self.fail("Сервер Vite завершил работу.")
            return
        if not self.started:
            if (self.api is None or self.api.started) and listening(5173) and ready():
                self.started = True
                self.status.configure(text="Сайт работает. Это окно можно свернуть.")
                self.site_button.configure(state="normal")
                self.docs_button.configure(state="normal")
                os.startfile(SITE)
                if not self.worker and not self.vite:
                    self.window.destroy()
                    return
            elif time.monotonic() > self.deadline:
                self.fail("Серверы не ответили за минуту.")
                return
        self.window.after(1500 if self.started else 250, self.check)

    def fail(self, message):
        messagebox.showerror("Кампус", f"{message}\n\nЖурнал запуска\n{LOG}", parent=self.window)
        self.stop()

    def stop(self):
        if self.stopping:
            return
        self.stopping = True
        self.status.configure(text="Останавливаем серверы…")
        for button in (self.site_button, self.docs_button, self.stop_button):
            button.configure(state="disabled")
        if self.api:
            self.api.should_exit = True
        if self.vite and self.vite.poll() is None:
            self.vite.terminate()
        self.wait_for_exit()

    def wait_for_exit(self):
        if (self.worker and self.worker.is_alive()) or (self.vite and self.vite.poll() is None):
            self.window.after(100, self.wait_for_exit)
        else:
            self.window.destroy()


def main():
    DATA.mkdir(exist_ok=True)
    logging.basicConfig(filename=LOG, encoding="utf-8", level=logging.INFO)
    with (DATA / "launcher.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            # Повторный щелчок открывает сайт без второй копии серверов.
            for _ in range(40):
                if listening(8000) and listening(5173) and ready():
                    os.startfile(SITE)
                    return
                time.sleep(0.25)
            messagebox.showinfo("Кампус", "Проверьте уже открытое окно «Кампус — управление».")
            return
        window = tk.Tk()
        Campus(window)
        window.mainloop()


if __name__ == "__main__":
    main()
