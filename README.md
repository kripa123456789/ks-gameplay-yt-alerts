# KS Gameplay — Free, Ad-Free YouTube → Discord + Telegram Alerts

Runs 24/7 on **GitHub Actions (free)** and posts new YouTube videos & Shorts straight to **Discord** (`#🎬・videos`) and optionally a **Telegram Channel** — **zero ads, zero third-party branding, unlimited channels, no PC needed!**

Already pre-configured for **KS Gameplay : Offroad Driving Game** (`UCYWDUbrJEJSHT6WdysBcf7w`).

## Optional GitHub Secrets
| Secret Name | Purpose |
|---|---|
| `DISCORD_WEBHOOK_URL` | Discord webhook URL for `#🎬・videos` |
| `TELEGRAM_BOT_TOKEN` | Token from `@BotFather` (auto-skipped if unset) |
| `TELEGRAM_CHAT_ID` | `@your_channel_username` or numeric `-100...` chat ID (bot must be Admin) |
| `FACEBOOK_PAGE_ID` / `FACEBOOK_ACCESS_TOKEN` | Optional Graph API Page posting (auto-skipped if unset) |

## Instant 5–10 Min Polling (`cron-job.org`)
GitHub's free built-in `schedule` cron can lag 3–7 hours. Because this repo is **public** (zero secrets committed — all tokens live in GitHub Secrets), Actions minutes are unlimited and free:
1. Create a fine-grained GitHub token with **ONLY** `Actions: Read and write` on this repo.
2. Point a free `cron-job.org` job (every 5 or 10 minutes) to:
   - **Method:** `POST`
   - **URL:** `https://api.github.com/repos/kripa123456789/ks-gameplay-yt-alerts/actions/workflows/youtube-alerts.yml/dispatches`
   - **Body:** `{"ref":"main"}`
   - **Headers:** `Authorization: Bearer <TOKEN>`, `Accept: application/vnd.github+json`, `Content-Type: application/json`

## Local Test
```bash
python check_youtube.py --dry-run
```
