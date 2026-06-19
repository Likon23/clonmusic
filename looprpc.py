"""
LoopRPC — окно: вставь ссылку (YouTube / SoundCloud / Яндекс Музыка),
жми «Старт» — Discord бесконечно показывает «Слушает …» с ползунком и обложкой.
"""

import threading
import time
import asyncio
import tkinter as tk
from tkinter import ttk, messagebox

from pypresence import Presence
from pypresence.types import ActivityType

CLIENT_ID = "1517631715663937681"  # твой Application ID

stop_event = threading.Event()
worker = None


def fetch_meta(url):
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    return {
        "title": info.get("track") or info.get("title") or "Unknown",
        "artist": info.get("artist") or info.get("uploader") or info.get("channel") or "Unknown",
        "duration": int(info.get("duration") or 0),
        "thumb": info.get("thumbnail"),
        "url": info.get("webpage_url") or url,
    }


def rpc_loop(url, title, artist, duration, set_status):
    asyncio.set_event_loop(asyncio.new_event_loop())  # свой event loop в потоке

    set_status("Получаю данные о треке…")
    try:
        meta = fetch_meta(url)
    except Exception as e:
        set_status(f"Не удалось разобрать ссылку: {e}")
        return

    title = title or meta["title"]
    artist = artist or meta["artist"]
    duration = duration or meta["duration"] or 180
    thumb = meta["thumb"]
    link = meta["url"]

    rpc = Presence(CLIENT_ID)
    try:
        rpc.connect()
    except Exception:
        set_status("Discord не найден. Запусти десктоп-клиент Discord и попробуй снова.")
        return

    set_status(f"\u25b6 {artist} — {title}  ({duration} c)")

    while not stop_event.is_set():
        start = int(time.time())
        end = start + duration
        payload = dict(
            activity_type=ActivityType.LISTENING,
            details=title,
            state=artist,
            start=start, end=end,
            large_text=f"{artist} — {title}",
            buttons=[{"label": "Слушать", "url": link}],
        )
        if thumb:
            payload["large_image"] = thumb
        try:
            rpc.update(**payload)
        except Exception as e:
            set_status(f"Ошибка обновления: {e}")
            break
        waited, total = 0, max(duration, 15)
        while waited < total and not stop_event.is_set():
            time.sleep(1)
            waited += 1

    try:
        rpc.clear()
        rpc.close()
    except Exception:
        pass
    set_status("\u23f9 Остановлено")


root = tk.Tk()
root.title("LoopRPC")
root.geometry("440x320")
root.resizable(False, False)

url_var = tk.StringVar()
title_var = tk.StringVar()
artist_var = tk.StringVar()
dur_var = tk.StringVar()
status_var = tk.StringVar(value="Готов")

frm = ttk.Frame(root, padding=16)
frm.pack(fill="both", expand=True)

ttk.Label(frm, text="Ссылка (YouTube / SoundCloud / Яндекс Музыка)").pack(anchor="w")
ttk.Entry(frm, textvariable=url_var, width=52).pack(fill="x", pady=(2, 10))

row = ttk.Frame(frm); row.pack(fill="x")
left = ttk.Frame(row); left.pack(side="left", expand=True, fill="x", padx=(0, 6))
right = ttk.Frame(row); right.pack(side="left", expand=True, fill="x")
ttk.Label(left, text="Название (необяз.)").pack(anchor="w")
ttk.Entry(left, textvariable=title_var).pack(fill="x")
ttk.Label(right, text="Автор (необяз.)").pack(anchor="w")
ttk.Entry(right, textvariable=artist_var).pack(fill="x")

ttk.Label(frm, text="Длительность в секундах (необяз., если ссылка не отдаёт)").pack(anchor="w", pady=(10, 0))
ttk.Entry(frm, textvariable=dur_var, width=12).pack(anchor="w", pady=(2, 12))


def set_status(text):
    root.after(0, lambda: status_var.set(text))


def start():
    global worker
    if worker and worker.is_alive():
        return
    url = url_var.get().strip()
    if not url:
        messagebox.showwarning("LoopRPC", "Вставь ссылку")
        return
    duration = None
    if dur_var.get().strip():
        try:
            duration = int(dur_var.get().strip())
        except ValueError:
            messagebox.showwarning("LoopRPC", "Длительность — это число секунд")
            return
    stop_event.clear()
    worker = threading.Thread(
        target=rpc_loop,
        args=(url, title_var.get().strip() or None, artist_var.get().strip() or None, duration, set_status),
        daemon=True,
    )
    worker.start()


def stop():
    stop_event.set()


btns = ttk.Frame(frm); btns.pack(fill="x")
ttk.Button(btns, text="Старт", command=start).pack(side="left", expand=True, fill="x", padx=(0, 4))
ttk.Button(btns, text="Стоп", command=stop).pack(side="left", expand=True, fill="x", padx=(4, 0))

ttk.Label(frm, textvariable=status_var, foreground="#555").pack(anchor="w", pady=(12, 0))


def on_close():
    stop_event.set()
    root.after(300, root.destroy)


root.protocol("WM_DELETE_WINDOW", on_close)
root.mainloop()
