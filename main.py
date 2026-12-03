"""Jarvis backend. Запуск: uvicorn main:app --host 0.0.0.0 --port 8000"""
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

import storage
from analyzer import analyze_pgn, summary_to_text
from llm_helper import generate_jarvis_response
from monitor import start_monitor

API_KEY = os.getenv("JARVIS_API_KEY", "change-me")
PLAYER_NAME = os.getenv("PLAYER_NAME", "Ivanov")  # фамилия как в PGN

storage.init_db()


@asynccontextmanager
async def lifespan(app: FastAPI):
    sched = start_monitor()
    yield
    sched.shutdown(wait=False)


app = FastAPI(title="Jarvis", lifespan=lifespan)


def auth(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(401, "bad key")


class AnalyzeReq(BaseModel):
    pgn: str
    player_name: str | None = None


@app.post("/chess/analyze", dependencies=[Depends(auth)])
def analyze(req: AnalyzeReq):
    """Анализ PGN движком и сохранение в БД (sync def -> уходит в threadpool)."""
    if storage.has_game(req.pgn):  # не гоняем движок по уже известной партии
        return {"new": False}
    try:
        summary = analyze_pgn(req.pgn, req.player_name or PLAYER_NAME)
    except ValueError as e:
        raise HTTPException(400, str(e))
    is_new = storage.save_game(req.pgn, summary)
    return {"new": is_new, "summary": summary, "text": summary_to_text(summary)}


def _daypart() -> str:
    h = datetime.now().hour
    return "Доброе утро" if 5 <= h < 12 else "Добрый день" if h < 18 else "Добрый вечер" if h < 23 else "Доброй ночи"


@app.get("/greeting/context", dependencies=[Depends(auth)])
def greeting_context(mark_seen: bool = True):
    """Вызывается Android-клиентом при активации. Возвращает системный промпт для LLM."""
    unseen = storage.get_unseen()
    games_text = "\n".join(f"- {summary_to_text(s)}" for _, s in unseen)
    system_prompt = (
        "Ты — Джарвис, вежливый британский дворецкий-ИИ с тонкой иронией. "
        "Обращайся к пользователю «сэр». Говори кратко (2–3 предложения), без списков и markdown — "
        "текст будет озвучен голосом.\n"
        f"Приветствие по времени суток: «{_daypart()}».\n"
    )
    if unseen:
        system_prompt += ("Появились новые партии пользователя. Поприветствуй, упомяни итог и главную ошибку "
                          "с лёгкой иронией:\n" + games_text)
    else:
        system_prompt += "Новых партий нет — просто поприветствуй и спроси, чем можешь помочь."
    message = generate_jarvis_response(system_prompt)  # готовая фраза для TTS
    if mark_seen and unseen:
        storage.mark_greeted([i for i, _ in unseen])
    return {"has_new_games": bool(unseen), "message": message}


@app.post("/chess/chesscom-review", dependencies=[Depends(auth)])
def chesscom_review():
    """Заглушка под Playwright: загрузить последнюю PGN на Chess.com и запустить Game Review."""
    pgn = storage.get_last_pgn()
    if not pgn:
        raise HTTPException(404, "Нет сохранённых партий")
    return {"status": "queued"}
  
