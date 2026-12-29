"""
Free, ad-free YouTube -> Discord Webhook (+ optional Telegram Channel & Facebook Page) poster.
Zero external dependencies — designed for GitHub Actions.

Usage:
  python check_youtube.py --dry-run   # Preview what would be posted
  python check_youtube.py --seed      # Mark all current videos as seen (no posts)
  python check_youtube.py             # Check feeds & post any new videos
"""

from __future__ import annotations

import argparse
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent
CHANNELS_FILE = BASE_DIR / "channels.json"
STATE_FILE = BASE_DIR / "state.json"
FB_GRAPH_VERSION = "v27.0"

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def fetch_feed(channel_id: str) -> list[dict[str, Any]]:
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "KSGameplayAlerts/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    entries: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", NS):
        vid_el = entry.find("yt:videoId", NS)
        title_el = entry.find("atom:title", NS)
        pub_el = entry.find("atom:published", NS)
        link_el = entry.find("atom:link[@rel='alternate']", NS)
        if vid_el is None or not vid_el.text:
            continue
        vid_id = vid_el.text.strip()
        href = (
            link_el.attrib.get("href", "")
            if link_el is not None
            else f"https://www.youtube.com/watch?v={vid_id}"
        )
        entries.append({
            "id": vid_id,
            "title": (title_el.text or "").strip() if title_el is not None else "",
            "published": (pub_el.text or "").strip() if pub_el is not None else "",
            "url": href,
            "is_short": "/shorts/" in href,
        })
    entries.reverse()
    return entries


def post_discord_webhook(
    webhook_url: str,
    username: str,
    content: str,
    avatar_url: str | None = None,
) -> None:
    payload: dict[str, Any] = {
        "username": username,
        "content": content,
        "allowed_mentions": {"parse": ["everyone", "roles"]},
    }
    if avatar_url:
        payload["avatar_url"] = avatar_url
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "KSGameplayAlerts/1.0",
        },
        method="POST",
    )
    for _ in range(4):
        try:
            with urllib.request.urlopen(req, timeout=25):
                return
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            if e.code == 429:
                try:
                    wait = float(json.loads(body).get("retry_after", 2.0)) + 0.5
                except Exception:
                    wait = 2.5
                time.sleep(wait)
                continue
            raise RuntimeError(f"Discord webhook HTTP {e.code}: {body[:200]}") from e
    raise RuntimeError("Exceeded Discord webhook retries.")


def resolve_facebook_page_token(page_id: str, token: str) -> str:
    """If the user supplied a System User token, fetch the Page Access Token automatically."""
    qs = urllib.parse.urlencode({"fields": "access_token", "access_token": token})
    url = f"https://graph.facebook.com/{FB_GRAPH_VERSION}/{page_id}?{qs}"
    req = urllib.request.Request(url, headers={"User-Agent": "KSGameplayAlerts/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("access_token"):
                return str(data["access_token"])
    except Exception:
        pass
    return token


def post_telegram(bot_token: str, chat_id: str, text_html: str) -> None:
    """Send an HTML message to a Telegram channel via Bot API (never log bot_token)."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text_html,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "KSGameplayAlerts/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            if res.get("ok"):
                msg_id = (res.get("result") or {}).get("message_id")
                print(f"  + Posted to Telegram (message_id: {msg_id})")
            else:
                print(f"  ! Telegram API returned ok=false: {str(res.get('description', ''))[:200]}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"  ! Telegram post failed (HTTP {e.code}): {body[:200]}")
    except Exception as e:
        # Avoid echoing URLs containing bot tokens
        print(f"  ! Telegram post error ({type(e).__name__})")


def post_facebook_page(page_id: str, access_token: str, message: str, link: str) -> None:
    page_token = resolve_facebook_page_token(page_id, access_token)
    url = f"https://graph.facebook.com/{FB_GRAPH_VERSION}/{page_id}/feed"
    form = urllib.parse.urlencode({
        "message": message,
        "link": link,
        "access_token": page_token,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=form,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "KSGameplayAlerts/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            print(f"  + Posted to Facebook Page (post id: {res.get('id')})")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"  ! Facebook Page post failed (HTTP {e.code}): {body[:250]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Post new YouTube videos to Discord, optional Telegram & Facebook Page.")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without posting or saving state.")
    parser.add_argument("--seed", action="store_true", help="Save all currently visible video IDs as seen without posting.")
    args = parser.parse_args()

    channels = load_json(CHANNELS_FILE, [])
    state: dict[str, list[str]] = load_json(STATE_FILE, {})

    default_webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    tg_bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    tg_enabled = bool(tg_bot_token and tg_chat_id)
    fb_page_id = os.environ.get("FACEBOOK_PAGE_ID", "").strip()
    fb_access_token = os.environ.get("FACEBOOK_ACCESS_TOKEN", "").strip()
    fb_enabled = bool(fb_page_id and fb_access_token)

    if not args.dry_run and not args.seed and not default_webhook and not tg_enabled and not fb_enabled:
        if not any(os.environ.get(ch.get("webhook_env", ""), "").strip() for ch in channels):
            sys.exit("ERROR: None of Discord, Telegram, or Facebook secrets are set.")

    changed = False
    posted_count = 0

    for ch in channels:
        if not ch.get("enabled", True):
            continue
        name = ch["name"]
        cid = ch["channel_id"]
        webhook_url = os.environ.get(ch.get("webhook_env", ""), "").strip() or default_webhook
        ping_role_id = (ch.get("ping_role_id") or "").strip()
        avatar_url = (ch.get("avatar_url") or "").strip() or None

        try:
            entries = fetch_feed(cid)
        except Exception as e:
            print(f"! Failed fetching RSS for {name} ({cid}): {e}")
            continue

        seen = state.get(cid, [])
        seen_set = set(seen)

        # First-time channel safety: seed instead of spamming 15 old videos
        if cid not in state or args.seed:
            new_ids = [e["id"] for e in entries if e["id"] not in seen_set]
            if new_ids:
                state[cid] = (seen + new_ids)[-100:]
                changed = True
                print(f"= Seeded {len(new_ids)} existing videos for {name} (skipping old posts).")
            else:
                print(f"= No new videos to seed for {name}.")
            continue

        new_entries = [e for e in entries if e["id"] not in seen_set]
        if not new_entries:
            print(f"= Up to date: {name}")
            continue

        for entry in new_entries:
            template = ch.get("short_message") if entry["is_short"] else ch.get("message")
            if not template:
                template = "🎬 **{channel}** just posted a new video!"
            header = template.format(channel=name, title=entry["title"])
            ping_everyone = bool(ch.get("ping_everyone", False))
            ping = "@everyone " if ping_everyone else (f"<@&{ping_role_id}> " if ping_role_id else "")
            discord_content = f"{ping}{header}\n{entry['url']}"

            fb_prefix = "📱 New Short" if entry["is_short"] else "🎬 New Video"
            fb_message = f"{fb_prefix}: {entry['title']}\n\nWatch now 👇\n{entry['url']}"

            tg_prefix = "📱 New Short" if entry["is_short"] else "🎬 New Video"
            safe_ch = html.escape(name)
            safe_title = html.escape(entry["title"])
            safe_url = html.escape(entry["url"], quote=True)
            tg_message = (
                f"<b>{tg_prefix} on {safe_ch}!</b>\n"
                f"{safe_title}\n\n"
                f"{safe_url}"
            )

            if args.dry_run:
                print(f"[DRY RUN] Would post for {name}: {entry['title']} -> {entry['url']}")
                print(
                    f"          Discord: YES | Telegram: {'YES' if tg_enabled else 'SKIP (secrets not set yet)'} "
                    f"| Facebook Page: {'YES' if fb_enabled else 'SKIP (secrets not set yet)'}"
                )
                continue

            posted_any = False
            if webhook_url:
                post_discord_webhook(webhook_url, name, discord_content, avatar_url=avatar_url)
                print(f"+ Posted to Discord: {name} — {entry['title']}")
                posted_any = True

            if tg_enabled and ch.get("telegram_enabled", True):
                post_telegram(tg_bot_token, tg_chat_id, tg_message)
                posted_any = True

            if fb_enabled and ch.get("facebook_enabled", True):
                post_facebook_page(fb_page_id, fb_access_token, fb_message, entry["url"])
                posted_any = True

            if posted_any:
                seen.append(entry["id"])
                seen_set.add(entry["id"])
                state[cid] = seen[-100:]
                changed = True
                posted_count += 1
                time.sleep(0.6)

    if changed and not args.dry_run:
        save_json(STATE_FILE, state)
        print(f"Saved state.json (posted {posted_count} new video(s)).")


if __name__ == "__main__":
    main()
