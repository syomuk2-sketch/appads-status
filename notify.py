"""어제 결과(prev.json)와 오늘 결과(data.json)를 비교해 텔레그램으로 알립니다.

필요한 환경 변수 (GitHub Secrets)
  TELEGRAM_BOT_TOKEN  BotFather가 준 봇 토큰
  TELEGRAM_CHAT_ID    알림을 받을 채팅(개인 또는 그룹) ID
선택
  PAGE_URL            메시지 끝에 붙일 현황 페이지 주소
  NOTIFY_ALWAYS       "false"면 변동이 없는 날은 보내지 않음 (기본 true)
"""
import html
import json
import os
import sys

import requests

GAP = ("wrong_id", "missing", "nofile")


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return {r["seller_id"]: r for r in json.load(f)}
    except (FileNotFoundError, ValueError):
        return {}


def counts(rows):
    rows = list(rows)
    ok = sum(r["status_code"] == "ok" for r in rows)
    gap = sum(r["status_code"] in GAP for r in rows)
    re_ = len(rows) - ok - gap
    rate = round(ok / (ok + gap) * 100) if ok + gap else 0
    return ok, gap, re_, rate


def label(r):
    return f"{html.escape(str(r.get('name', '')))} (seller_id {r['seller_id']})"


def build(prev, cur, page_url=""):
    lines = []
    better, worse, other, domains = [], [], [], []
    for sid, r in sorted(cur.items()):
        p = prev.get(sid)
        if not p:
            other.append(f"• {label(r)}: 새로 추가 · {html.escape(r['status'])}")
            continue
        if p["status_code"] != r["status_code"]:
            line = f"• {label(r)}: {html.escape(p['status'])} → <b>{html.escape(r['status'])}</b>"
            if r.get("note") and r["status_code"] != "ok":
                line += f"\n  {html.escape(r['note'])}"
            if r["status_code"] == "ok":
                better.append(line)
            elif p["status_code"] == "ok":
                worse.append(line)
            else:
                other.append(line)
        if r.get("domain_changed") == "yes" and r.get("domain") != p.get("domain"):
            domains.append(f"• {label(r)}: {html.escape(str(r.get('domain_prev', '')))} → {html.escape(str(r['domain']))}")
    for sid, p in sorted(prev.items()):
        if sid not in cur:
            other.append(f"• {label(p)}: 목록에서 빠짐")

    ok, gap, re_, rate = counts(cur.values())
    _, _, _, prev_rate = counts(prev.values()) if prev else (0, 0, 0, rate)
    diff = rate - prev_rate
    head = f"<b>app-ads.txt 일일 점검</b>\n정상 {ok} · 수정 요청 {gap} · 다시 확인 {re_} · 반영률 {rate}%"
    if prev and diff:
        head += f" ({'+' if diff > 0 else ''}{diff}%p)"
    lines.append(head)

    changed = bool(worse or better or other or domains)
    if worse:
        lines += ["", "<b>⚠ 문제가 생긴 앱</b>"] + worse
    if domains:
        lines += ["", "<b>구글 플레이 웹사이트가 바뀐 앱</b>"] + domains
    if better:
        lines += ["", "<b>정상이 된 앱</b>"] + better
    if other:
        lines += ["", "<b>그 밖의 변동</b>"] + other
    if not changed:
        lines += ["", "어제와 달라진 앱은 없습니다."]
    if page_url:
        lines += ["", page_url]
    return "\n".join(lines), changed


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 없어 알림을 건너뜁니다.")
        return
    prev = load(sys.argv[1] if len(sys.argv) > 1 else "prev.json")
    cur = load("data.json")
    text, changed = build(prev, cur, os.environ.get("PAGE_URL", ""))
    if not changed and os.environ.get("NOTIFY_ALWAYS", "true").lower() == "false":
        print("변동 없음, 알림 생략")
        return
    r = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat, "text": text[:4000], "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=30,
    )
    print("텔레그램 응답:", r.status_code, r.text[:200])
    r.raise_for_status()


if __name__ == "__main__":
    main()
