import argparse
import json
import re
import time
import urllib.parse
import urllib.request


def extract_bvid(value: str) -> str:
    if value.startswith("BV") and len(value) >= 12:
        return value
    match = re.search(r"(BV[0-9A-Za-z]{10,})", value)
    if match:
        return match.group(1)
    parsed = urllib.parse.urlparse(value)
    if parsed.path:
        match = re.search(r"(BV[0-9A-Za-z]{10,})", parsed.path)
        if match:
            return match.group(1)
    raise ValueError("未找到 BV 号")


def build_cookie_header(jar) -> str:
    parts = []
    for cookie in jar:
        if "bilibili.com" in cookie.domain:
            parts.append(f"{cookie.name}={cookie.value}")
    return "; ".join(parts)


def chrome_bilibili_cookies():
    import browser_cookie3

    return browser_cookie3.chrome(domain_name=".bilibili.com")


def http_get_json(url: str, headers: dict, retries: int = 3):
    last_error = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
            return json.loads(data.decode("utf-8"))
        except Exception as exc:
            last_error = exc
            time.sleep(1 + attempt)
    raise last_error


def get_aid_by_bvid(bvid: str, headers: dict) -> int:
    url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
    data = http_get_json(url, headers)
    if data.get("code") != 0 or not data.get("data"):
        raise RuntimeError(f"获取视频信息失败: {data}")
    return int(data["data"]["aid"])


def fetch_main_replies(oid: int, headers: dict, sleep_s: float, max_pages: int | None, max_comments: int | None):
    next_page = 0
    pages = 0
    all_replies = []
    while True:
        url = (
            "https://api.bilibili.com/x/v2/reply/main"
            f"?type=1&oid={oid}&next={next_page}&mode=3&plat=1"
        )
        data = http_get_json(url, headers)
        if data.get("code") != 0:
            raise RuntimeError(f"评论接口返回异常: {data}")
        payload = data.get("data") or {}
        replies = payload.get("replies") or []
        all_replies.extend(replies)
        pages += 1
        if max_comments and len(all_replies) >= max_comments:
            all_replies = all_replies[:max_comments]
            break
        cursor = payload.get("cursor") or {}
        if cursor.get("is_end") == 1:
            break
        next_page = cursor.get("next", next_page + 1)
        if max_pages and pages >= max_pages:
            break
        if sleep_s > 0:
            time.sleep(sleep_s)
    return all_replies


def fetch_sub_replies(oid: int, root_rpid: int, headers: dict, sleep_s: float):
    pn = 1
    all_replies = []
    while True:
        url = (
            "https://api.bilibili.com/x/v2/reply/reply"
            f"?type=1&oid={oid}&root={root_rpid}&pn={pn}&ps=20"
        )
        data = http_get_json(url, headers)
        if data.get("code") != 0:
            raise RuntimeError(f"子评论接口返回异常: {data}")
        payload = data.get("data") or {}
        replies = payload.get("replies") or []
        all_replies.extend(replies)
        page = payload.get("page") or {}
        total = int(page.get("count") or 0)
        if total and len(all_replies) >= total:
            break
        if not replies:
            break
        pn += 1
        if sleep_s > 0:
            time.sleep(sleep_s)
    return all_replies


def normalize_reply(reply: dict, sub_replies: list | None):
    member = reply.get("member") or {}
    content = reply.get("content") or {}
    return {
        "like": reply.get("like"),
        "uname": member.get("uname"),
        "message": content.get("message"),
        "sub_replies": sub_replies or [],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", help="BV 号或视频链接")
    parser.add_argument("-o", "--output", default="comments.json")
    parser.add_argument("--sleep", type=float, default=0.3)
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--max-comments", type=int, default=None)
    args = parser.parse_args()

    bvid = extract_bvid(args.video)
    jar = chrome_bilibili_cookies()
    cookie_header = build_cookie_header(jar)
    if not cookie_header:
        raise RuntimeError("未读取到 Chrome 中的 B 站 Cookie")

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Cookie": cookie_header,
        "Referer": f"https://www.bilibili.com/video/{bvid}",
        "Accept": "application/json, text/plain, */*",
    }

    oid = get_aid_by_bvid(bvid, headers)
    main_replies = fetch_main_replies(oid, headers, args.sleep, args.max_pages, args.max_comments)

    results = []
    for reply in main_replies:
        root_rpid = reply.get("rpid")
        sub_replies = []
        if reply.get("count"):
            sub_replies_raw = fetch_sub_replies(oid, root_rpid, headers, args.sleep)
            sub_replies = [normalize_reply(r, None) for r in sub_replies_raw]
        results.append(normalize_reply(reply, sub_replies))

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(
            {
                "bvid": bvid,
                "count": len(results),
                "replies": results,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"已保存 {len(results)} 条一级评论，输出文件: {args.output}")


if __name__ == "__main__":
    main()
