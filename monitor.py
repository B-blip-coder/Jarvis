"""Фоновый мониторинг новых партий на Chess.com."""
import os

import requests
from apscheduler.schedulers.background import BackgroundScheduler

import storage
from analyzer import analyze_pgn

USERNAME = os.getenv("CHESSCOM_USERNAME", "your_username")
HEADERS = {"User-Agent": f"JarvisChessAssistant/1.0 (user: {USERNAME})"}
LAST_N = 5  # сколько последних партий проверять за цикл


def check_new_games():
    try:
        r = requests.get(f"https://api.chess.com/pub/player/{USERNAME}/games/archives",
                         headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return
        archives = r.json().get("archives", [])
        if not archives:
            return
        r = requests.get(archives[-1], headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return
        games = r.json().get("games", [])[-LAST_N:]

        first_run = storage.is_empty()
        for i, g in enumerate(games):  # от старых к новым
            pgn = g.get("pgn")
            if not pgn or g.get("rules") != "chess" or storage.has_game(pgn):
                continue  # дубликаты не анализируем повторно
            summary = analyze_pgn(pgn, USERNAME)
            # при первом запуске приветствие только про самую свежую партию
            storage.save_game(pgn, summary, greeted=first_run and i != len(games) - 1)
    except Exception as e:
        print(f"Ошибка мониторинга: {e}")


def start_monitor() -> BackgroundScheduler:
    sched = BackgroundScheduler()
    sched.add_job(check_new_games, "interval", minutes=30)
    sched.start()
    sched.add_job(check_new_games)  # и сразу один раз при старте
    return sched
  
