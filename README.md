# KS Gameplay — Free, Ad-Free YouTube → Discord Alerts

Runs 24/7 on **GitHub Actions (free)** and posts new YouTube videos & Shorts straight to `#🎬・videos` via a **Discord Webhook** — **zero ads, zero `"Try NotifyMe"` links, unlimited channels, no PC needed!**

Already pre-configured for **KS Gameplay : Offroad Driving Game** (`UCYWDUbrJEJSHT6WdysBcf7w`) and pre-seeded with your 15 latest videos so it won’t spam old uploads.

---

## 3-Minute One-Time Setup on GitHub

1. **Create a new GitHub repo** (private or public — **private** is fine!):
   - Go to [github.com/new](https://github.com/new)
   - Name it: `ks-gameplay-yt-alerts`
   - Leave README unchecked → click **Create repository**.
2. **Push this folder** (or run `gh auth login` and ask me to push it for you!).
3. **Add your Discord Webhook Secret** *(the URL is saved privately on your PC in `ks-gameplay-discord/.webhook_url.txt`)*:
   - On your new GitHub repo → **Settings → Secrets and variables → Actions → New repository secret**
   - Name: **`DISCORD_WEBHOOK_URL`**
   - Secret: paste the URL from `.webhook_url.txt`
   - Click **Add secret**.
4. **Confirm Actions can save `state.json`:**
   - **Settings → Actions → General → Workflow permissions** → choose **Read and write permissions** → **Save**.
5. **Run a quick test:**
   - Go to the **Actions** tab → **YouTube to Discord Alerts** → click **Run workflow**!
   - Once you see your next video post cleanly with zero ads, you can remove **NotifyMe** from your Discord server.

---

## Add Another Channel Later (e.g., Dogbite Games)
Edit `channels.json` and add another entry:
```json
{
  "name": "Dogbite Games",
  "channel_id": "UC_PASTE_CHANNEL_ID_HERE",
  "ping_role_id": "",
  "message": "🎮 New trailer/video from **{channel}**!",
  "short_message": "📱 New Short from **{channel}**!",
  "enabled": true
}
```
On the very next run, it automatically seeds old videos (no spam!) and then posts every new upload cleanly!
