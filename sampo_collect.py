# -*- coding: utf-8 -*-
"""#ワガママサーンポ のポストを X API（公式・従量課金）で集めて data/posts.js を書き出す。

使い方（_wagamama.sampo フォルダで）:
    python sampo_collect.py            … 前回の放送（日曜15時）以降のポストをまとめる
    python sampo_collect.py --mock FILE … X API の応答 JSON を使って試す（通信しない）

X の Bearer Token は、環境変数 X_BEARER_TOKEN か、このファイルと同じ場所の x_token.txt に置く。
14:30 にもう一度実行すれば、その時点までの滑り込み分も入った状態に書き直される
（同じ日に同じポストを読み直しても X の料金は二重にかからない）。
写真は data/photos/ に保存し、保存できなかったものは X の画像 URL のまま使う。
環境変数 SAMPO_OUT で書き出し先を変えられる（既定は data/posts.js）。
"""
import json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

HASHTAG = "#ワガママサーンポ"
JST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
PHOTOS = os.path.join(DATA, "photos")


def period(now):
    """前回の放送（直前の日曜15:00 JST）から今まで。"""
    days = (now.weekday() - 6) % 7          # 日曜=6
    last = (now - timedelta(days=days)).replace(hour=15, minute=0, second=0, microsecond=0)
    if last >= now:
        last -= timedelta(days=7)
    return last, now


def token():
    t = os.environ.get("X_BEARER_TOKEN")
    if not t:
        p = os.path.join(HERE, "x_token.txt")
        if os.path.exists(p):
            t = open(p, encoding="utf-8").read().strip()
    if not t:
        sys.exit("X の Bearer Token がありません（X_BEARER_TOKEN か x_token.txt）")
    return t


def search(start, end):
    params = {
        "query": f"{HASHTAG} -is:retweet",
        "start_time": start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "end_time": (end - timedelta(seconds=15)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_results": "100",
        "tweet.fields": "created_at,attachments,author_id,entities",
        "expansions": "author_id,attachments.media_keys",
        "user.fields": "name,username,profile_image_url",
        "media.fields": "type,url,preview_image_url",
    }
    pages, nxt = [], None
    while True:
        if nxt:
            params["next_token"] = nxt
        req = urllib.request.Request(
            "https://api.x.com/2/tweets/search/recent?" + urllib.parse.urlencode(params),
            headers={"Authorization": "Bearer " + token()})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = json.load(r)
        pages.append(page)
        nxt = page.get("meta", {}).get("next_token")
        if not nxt:
            return pages


def save_photo(url, key):
    os.makedirs(PHOTOS, exist_ok=True)
    ext = ".png" if url.endswith(".png") else ".jpg"
    path = os.path.join(PHOTOS, key + ext)
    if not os.path.exists(path):
        try:
            big = url + ("&" if "?" in url else "?") + "name=large"
            with urllib.request.urlopen(big, timeout=30) as r, open(path, "wb") as f:
                f.write(r.read())
        except Exception:
            return url
    return "data/photos/" + key + ext


def author(u, handle):
    a = {"name": u.get("name", handle), "handle": handle}
    if u.get("profile_image_url"):            # ないときは省略（表示側が頭文字の丸にする）
        a["avatar"] = u["profile_image_url"].replace("_normal.", "_400x400.")
    return a


def build(pages, start, end, download=True):
    users, media, posts = {}, {}, []
    for pg in pages:
        inc = pg.get("includes", {})
        users.update({u["id"]: u for u in inc.get("users", [])})
        media.update({m["media_key"]: m for m in inc.get("media", [])})
    for pg in pages:
        for t in pg.get("data", []):
            u = users.get(t.get("author_id"), {})
            photos = []
            for k in t.get("attachments", {}).get("media_keys", []):
                m = media.get(k, {})
                src = m.get("url") or m.get("preview_image_url")   # 動画はサムネイル
                if src:
                    photos.append({"src": save_photo(src, k) if download else src})
            created = datetime.fromisoformat(t["created_at"].replace("Z", "+00:00")).astimezone(JST)
            handle = u.get("username", "")
            posts.append({
                "id": t["id"],
                "url": f"https://x.com/{handle or 'i'}/status/{t['id']}",
                "author": author(u, handle),
                "createdAt": created.isoformat(timespec="seconds"),
                "text": t.get("text", ""),
                "photos": photos,
            })
    posts.sort(key=lambda p: p["createdAt"])
    return {"hashtag": HASHTAG,
            "period": {"from": start.strftime("%Y-%m-%d"), "to": end.strftime("%Y-%m-%d")},
            "collectedAt": end.isoformat(timespec="seconds"),
            "posts": posts}


def write(data, path):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("// " + HASHTAG + " まとめ（sampo_collect.py が自動で書き出し）\n")
        f.write("window.SAMPO_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n")
    os.replace(tmp, path)   # 書き出し途中のファイルを表示が読まないように


def main():
    now = datetime.now(JST)
    start, end = period(now)
    if len(sys.argv) > 2 and sys.argv[1] == "--mock":
        pages = [json.load(open(sys.argv[2], encoding="utf-8"))]
        data = build(pages, start, end, download=False)
    else:
        # SAMPO_NO_DOWNLOAD=1 のときは写真を保存せず X の画像 URL のまま使う（GitHub で動かす場合）
        data = build(search(start, end), start, end,
                     download=os.environ.get("SAMPO_NO_DOWNLOAD") != "1")
    out = os.environ.get("SAMPO_OUT") or os.path.join(DATA, "posts.js")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    write(data, out)
    n = sum(len(p["photos"]) for p in data["posts"])
    print(f"{len(data['posts'])}件（写真{n}枚）を {out} に書き出しました")


if __name__ == "__main__":
    main()
