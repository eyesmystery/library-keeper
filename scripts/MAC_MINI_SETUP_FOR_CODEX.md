# منار على الماك ميني — تعليمات الإعداد لـ Codex

> **لإبراهيم:** افتح Codex على الماك ميني داخل مجلد منار، واكتب له:
> «اقرأ scripts/MAC_MINI_SETUP_FOR_CODEX.md ونفّذه خطوة خطوة.»
> بعض الخطوات تحتاجك أنت: كلمة مرور الجهاز، وتسجيل الدخول في Tailscale، وفلاشة البيانات. Codex يوقف ويطلبها منك.

---

## Your role (Codex)

You are setting up «منار» (Manar), the Thalath library's book assistant, on this Mac mini as an always-on server.
Visitors open it from anywhere (Tailscale Funnel); the admin opens only from the team's own devices (Tailscale Serve);
Ibrahim (the developer) gives remote support through Tailscale. The app is already built and tested; your job is the
machine, not the code.

**Rules — follow all of them:**
1. **Talk to Ibrahim in Arabic.** Give times in Riyadh time.
2. **Never delete anything** (files, folders, database rows, backups). If something is in the way, rename it with a
   `.before-mini` suffix and say so.
3. **Do not edit the app's code** (`backend/`, `frontend/`, `admin/`, `scripts/`). If something in the app looks
   wrong, stop and report it — Ibrahim fixes it on his own Mac and ships an update.
4. **Ask before every `sudo` command and before any restart**, one short line saying what it does.
5. **Never print secrets**: passwords, password hashes, API keys, tokens (`data/inbox_send.json`, `~/.library_keeper/`).
6. Do one step at a time, check it, then go on. If a check fails twice, stop and report what you saw.
7. Keep a short Arabic report as you go in `reports/mac-mini-setup-<YYYY-MM-DD>.md` (create `reports/` if missing).

The app folder is the folder this file is in, one level up (`scripts/..`). Call it `$APP` below.

---

## Step 1 — Look at the machine

Run and note: `sw_vers`, `uname -m`, `whoami`, `df -h ~`, `networksetup -listallhardwareports`,
`ifconfig en0 | grep "status\|inet "`, `fdesetup status`.
- The Mac should be on an Ethernet cable (tell Ibrahim if it is only on Wi-Fi; continue anyway).
- Check `$APP` has `VERSION`, `data/library.db`, `scripts/install_mac_server.command`. If not, ask Ibrahim where the
  Manar Mac package was unzipped.

## Step 2 — Python

`python3 --version` must be 3.11 or newer and must not be `/usr/bin/python3` from Xcode tools if that is older.
If missing or too old: ask Ibrahim to install the latest Python from https://www.python.org/downloads/ (or, with his
approval, `brew install python`). Check again.

## Step 3 — Power (needs sudo — ask first)

```
sudo pmset -a sleep 0 disksleep 0 displaysleep 10 autorestart 1 womp 1 powernap 0
pmset -g | egrep "sleep|autorestart|womp"
```
Check: `sleep 0`, `autorestart 1`.

## Step 4 — Automatic login (Ibrahim does it in System Settings)

Manar starts after a user logs in, so after a power cut the Mac must log in by itself.
- If `fdesetup status` says FileVault is **On**, automatic login is not offered: tell Ibrahim, and let him decide
  (turning FileVault off is his call).
- Ask Ibrahim: System Settings → Users & Groups → «Automatically log in as» → this user.
- Check: `defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser` prints this user.

## Step 5 — Codex for Manar's chat

Manar's chat calls the `codex` command with the **library's own Codex account** (not Ibrahim's personal one).
- `command -v codex` must print a path. `codex login status` must show a signed-in account.
- Ask Ibrahim to confirm it is the library's account. If not: `codex logout` then `codex login` with the library's account
  (Ibrahim signs in).

## Step 6 — Tailscale

1. If `tailscale` is not found (also check `/Applications/Tailscale.app/Contents/MacOS/Tailscale`): ask Ibrahim to
   install Tailscale from https://tailscale.com/download/mac (or, with his approval, `brew install --cask tailscale`),
   open it once, and **sign in with his Tailscale account** (the same one as his own devices).
2. Machine name: try `tailscale set --hostname=manar`; if refused, ask Ibrahim to rename the machine to `manar` in
   https://login.tailscale.com/admin/machines . The name becomes part of the links.
3. Ask Ibrahim to turn on **HTTPS Certificates** in https://login.tailscale.com/admin/dns .
4. Check: `tailscale status` lists this machine; note its DNS name from `tailscale status --json` (`Self.DNSName`).

## Step 7 — The library's data (Ibrahim brings it on a USB stick)

The Mac mini must start from the **library's** data (accounts, ratings, staff edits, reports), copied from the
library's Windows PC — not from the package's data.
1. Ask Ibrahim: on the Windows PC, close the Manar server window, double-click `backup_now.bat`, double-click
   `remove_autostart.bat`, then copy the whole `data` folder to the USB stick. The Windows copy stays untouched.
2. Make sure no Manar server runs here (`lsof -iTCP:8802 -sTCP:LISTEN` prints nothing).
3. `mv "$APP/data" "$APP/data.package-original.before-mini"`, then copy the USB `data` folder to `$APP/data`
   (`cp -R`, keep the original on the stick).
4. Check the copy (read-only), from `$APP`:
   ```
   python3 -c "import sqlite3;c=sqlite3.connect('file:data/library.db?mode=ro',uri=True);print(c.execute('pragma quick_check').fetchone()[0]);print('books',c.execute('select count(*) from books').fetchone()[0]);print(c.execute('select username, role, active from staff_users').fetchall())"
   ```
   Expect `ok`, about 5,300+ books, and the staff accounts. Do not print anything else from `staff_users`.

## Step 8 — Install the server

```
cd "$APP" && zsh scripts/install_mac_server.command
```
It prepares Python, installs the requirements (waitress), takes a backup, starts Manar as a LaunchAgent
(`com.thalath.manar.server`, comes back after restarts and crashes), opens the two Tailscale links and turns on the
daily 03:15 backup. At the end it prints the visitors' link and the admin link — copy both into the report.
- If Tailscale prints a link to **enable Funnel**, give it to Ibrahim, wait for him, then run the installer again.
- If it fails, read `~/Library/Logs/Manar-server.log` (last 80 lines) and report.

## Step 9 — Ibrahim's developer account

```
cd "$APP" && backend/venv/bin/python scripts/set_developer.py --list
```
Ibrahim's account (`ibrahim`) must have the role `developer`. If it is `manager`, ask Ibrahim, then
`backend/venv/bin/python scripts/set_developer.py --grant ibrahim`. The developer can save AI keys and model
addresses from his own Tailscale devices (remote support); everyone else only on this Mac.

## Step 10 — Remote support for Ibrahim

1. **Screen Sharing:** ask Ibrahim to turn on System Settings → General → Sharing → Screen Sharing (only for this
   user). He reaches it from his Mac with `vnc://manar` over Tailscale.
2. **Remote Login (SSH), keys only:** ask Ibrahim for his SSH public key (the one line in `~/.ssh/id_ed25519.pub` on his
   Mac). Add it to `~/.ssh/authorized_keys` (`chmod 700 ~/.ssh; chmod 600 ~/.ssh/authorized_keys`). With his approval:
   `sudo systemsetup -setremotelogin on` (if refused, Ibrahim turns on Sharing → Remote Login) and write
   `/etc/ssh/sshd_config.d/100-manar.conf` with `PasswordAuthentication no` and `KbdInteractiveAuthentication no`
   (sudo). Test: Ibrahim runs `ssh <user>@manar` from his Mac.

## Step 11 — Checks

Run each and write the result in the report:
1. `zsh scripts/install_mac_server.command --status` — LaunchAgent running; ports 8802, 8803, 8804 answer 200.
2. `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8803/admin` → **404** (no admin for the public).
3. `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8804/admin` → **200**.
4. Ask Ibrahim, from a phone on mobile data (not the library Wi-Fi): the visitors' link opens Manar; the visitors'
   link + `/admin` shows «Not Found».
5. Ask Ibrahim, from his own Mac with Tailscale: `https://<name>:8443/admin` opens and he signs in; from a device
   without Tailscale the same link does not open.
6. Ask Ibrahim to ask the chat one question and confirm the answer came from the model (not the keyword fallback).
7. Admin → QR code shows the new visitors' link: Ibrahim prints it and replaces the old code in the library.
8. **Restart test (ask first):** `sudo shutdown -r now`. After it comes back, open Codex again, rerun check 1.

## Step 12 — Finish

Finish the Arabic report: what was done, the two links, the checks with their results, anything that failed or
waits for Ibrahim. Tell Ibrahim the report path. Do not commit, push or publish anything.
