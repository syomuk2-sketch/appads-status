"""매일 제휴 앱의 app-ads.txt를 확인해 data.json을 갱신합니다.

apps.json: 확인할 앱 목록 (seller_id, name, package / 또는 ads_txt_url)
data.json: 페이지가 읽는 결과. 이전 결과를 읽어 도메인 변경을 비교하고 덮어씁니다.
"""
import datetime
import json
import re
from urllib.parse import urlparse

import requests
from google_play_scraper import app as play_app

ASI = "huvleview.com"
TAG = "9941c420a660971f"
UA = {"User-Agent": "Mozilla/5.0 (compatible; HuvleAppAdsChecker/1.0)"}
KST = datetime.timezone(datetime.timedelta(hours=9))
STATUS = {"ok": "정상", "wrong_id": "번호 다름", "missing": "누락", "nofile": "파일 없음", "unreach": "확인 불가"}


def host_of(url):
    url = url if "://" in url else "https://" + url
    return (urlparse(url).hostname or "").lower()


def root_of(url):
    h = host_of(url)
    for p in ("www.", "m."):
        if h.startswith(p):
            return h[len(p):]
    return h


# 이 도메인 아래 주소는 각자 다른 사람의 사이트라 상위 도메인으로 올라가지 않음
SHARED = ("github.io", "blogspot.com", "herokuapp.com", "web.app", "firebaseapp.com", "cafe24.com")
TWO_LEVEL = ("co.kr", "or.kr", "ne.kr", "go.kr", "ac.kr", "pe.kr", "co.uk", "com.np", "co.jp")


def parent_of(root):
    """app.metroid.somcloud.com → somcloud.com 처럼 한 단계 위 도메인. 없으면 빈 문자열"""
    labels = root.split(".")
    if any(root.endswith(s) for s in SHARED):
        return ""
    base = 3 if ".".join(labels[-2:]) in TWO_LEVEL else 2
    return ".".join(labels[-base:]) if len(labels) > base else ""


def looks_html(text):
    head = text.lstrip()[:300].lower()
    return head.startswith("<!doctype") or head.startswith("<html") or "<body" in head


def get(url):
    """(결과, 최종 주소, 본문). 결과: 'ok' 파일 읽음, 'bad' 응답은 왔지만 파일 아님, 'down' 접속 실패"""
    try:
        r = requests.get(url, headers=UA, timeout=30, allow_redirects=True)
    except requests.RequestException:
        return "down", url, ""
    if r.status_code == 200 and not looks_html(r.text):
        r.encoding = r.encoding or "utf-8"
        return "ok", r.url, r.text
    return "bad", r.url, ""


def find_file(urls):
    reached = False
    for u in urls:
        res, final, text = get(u)
        if res == "ok":
            return "ok", final, text
        if res == "bad":
            reached = True
    return ("bad" if reached else "down"), urls[0], ""


def huvle_lines(text):
    return [l.strip() for l in text.splitlines() if ASI in l.lower()]


def has_own(lines, sid):
    for l in lines:
        parts = [p.strip().lower() for p in l.split("#")[0].split(",")]
        if len(parts) >= 2 and parts[0] == ASI and parts[1] == str(sid):
            return True
    return False


def check(app, prev):
    sid = app["seller_id"]
    now = datetime.datetime.now(KST).isoformat(timespec="minutes")
    row = dict(prev) if prev else {}
    row.update(seller_id=sid, name=app["name"], expected_line=f"{ASI}, {sid}, DIRECT, {TAG}", checked_at=now)
    row.setdefault("seller_name", app["name"])
    row.setdefault("domain_changed", "no")
    note = ""

    if app.get("ads_txt_url"):
        website = app["ads_txt_url"]
        root_urls = [app["ads_txt_url"]]
        alt_urls = []
    else:
        try:
            website = play_app(app["package"], lang="ko", country="kr").get("developerWebsite") or ""
        except Exception:
            website = ""
        if not website:
            row.update(status=STATUS["unreach"], status_code="unreach", note="구글 플레이에서 개발자 웹사이트를 읽지 못함")
            return keep_manual(row, prev)
        root = root_of(website)
        root_urls = [f"https://{root}/app-ads.txt", f"http://{root}/app-ads.txt"]
        parent = parent_of(root)
        if parent:
            root_urls += [f"https://{parent}/app-ads.txt", f"http://{parent}/app-ads.txt"]
        host = host_of(website)
        path = urlparse(website if "://" in website else "https://" + website).path.rstrip("/")
        alt_urls = [f"https://www.{root}/app-ads.txt"]
        if host != root:
            alt_urls.insert(0, f"https://{host}/app-ads.txt")
        if path:
            alt_urls.append(f"https://{host}{path}/app-ads.txt")

        new_domain = host + path
        old = row.get("domain") or ""
        if old and root_of(old) != root:
            row.update(domain_prev=old, domain_changed="yes", domain_changed_at=now)
            note = f"구글 플레이 웹사이트가 {old}에서 {new_domain}(으)로 바뀜. "
        row["domain"] = new_domain

    res, final, text = find_file(root_urls)
    if res == "ok":
        lines = huvle_lines(text)
        row["checked_url"] = final
        row["found_lines"] = " | ".join(lines)
        if has_own(lines, sid):
            code = "ok"
        elif lines:
            code = "wrong_id"
            note += "허블 줄은 있지만 자기 번호 줄이 없음"
        else:
            code = "missing"
            note += "app-ads.txt에 허블 줄이 없음"
    else:
        alt_res, alt_final, alt_text = find_file(alt_urls) if alt_urls else ("down", "", "")
        row["checked_url"] = root_urls[0]
        if alt_res == "ok":
            lines = huvle_lines(alt_text)
            row["found_lines"] = " | ".join(lines)
            code = "nofile"
            note += (f"파일이 {alt_final}에만 있음. 크롤러가 보는 루트({root_urls[0]})는 열리지 않음. "
                     "루트에 파일을 올리거나 리다이렉트 필요")
        else:
            row["found_lines"] = ""
            code = "nofile" if res == "bad" else "unreach"
            note += "app-ads.txt 파일이 열리지 않음" if code == "nofile" else "사이트가 열리지 않음"
    row.update(status=STATUS[code], status_code=code, note=note.strip())
    return keep_manual(row, prev)


def keep_manual(row, prev):
    """담당자가 직접 확인한 정상 결과는 자동 확인이 실패했을 때 유지"""
    if prev and str(prev.get("note", "")).startswith("담당자 확인") and row["status_code"] in ("unreach", "nofile"):
        keep = {k: prev[k] for k in ("status", "status_code", "found_lines", "note", "checked_url") if k in prev}
        row.update(keep)
    return row


def main():
    apps = json.load(open("apps.json", encoding="utf-8"))
    try:
        old = {r["seller_id"]: r for r in json.load(open("data.json", encoding="utf-8"))}
    except (FileNotFoundError, ValueError):
        old = {}
    out = []
    for a in apps:
        row = check(a, old.get(a["seller_id"]))
        print(a["seller_id"], a["name"], row["status"], row.get("note", ""))
        out.append(row)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
