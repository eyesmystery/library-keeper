#!/bin/zsh
# منار على الماك ميني (MINI، 2026-12-03): سيرفر دائم يفتح من أي مكان عبر Tailscale.
#   - الزوار: رابط عام ثابت (Tailscale Funnel)            ← المنفذ المحلي 8803
#   - الإدارة: من أجهزتكم داخل شبكة Tailscale فقط (Serve)  ← المنفذ المحلي 8804
#   - هذا الجهاز نفسه: http://127.0.0.1:8802/admin         ← حفظ المفاتيح وأول حساب
# يشتغل تلقائيًا بعد تسجيل الدخول، ويرجع لو توقف، ونسخة احتياطية كل يوم 03:15.
# الاستعمال:  انقر مرتين (أول مرة: زر أيمن ← فتح)
#             --status   حالة السيرفر وTailscale
#             --remove   إيقاف التشغيل الدائم وإغلاق روابط Tailscale
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.thalath.manar.server"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$HOME/Library/Logs/Manar-server.log"
LOCAL_PORT=8802; TAILNET_PORT=8804; PUBLIC_PORT=8803; ADMIN_HTTPS=8443
PY="$ROOT/backend/venv/bin/python"

TS=""
for c in tailscale /opt/homebrew/bin/tailscale /usr/local/bin/tailscale /Applications/Tailscale.app/Contents/MacOS/Tailscale; do
  if command -v "$c" >/dev/null 2>&1; then TS="$(command -v "$c")"; break; fi
done

ts_name() {   # اسم هذا الجهاز في شبكة Tailscale، مثل manar-mini.tail1a2b.ts.net
  [ -n "$TS" ] || return 1
  "$TS" status --json 2>/dev/null | "$PY" -c 'import json,sys
try: print((json.load(sys.stdin).get("Self") or {}).get("DNSName","").rstrip("."))
except Exception: pass'
}

if [ "$1" = "--status" ]; then
  launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null | grep -E "state|pid|last exit" || echo "السيرفر الدائم غير مثبّت."
  for p in $LOCAL_PORT $TAILNET_PORT $PUBLIC_PORT; do
    code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$p/" 2>/dev/null); echo "  المنفذ $p: ${code:-لا يرد}"
  done
  [ -n "$TS" ] && { "$TS" serve status; "$TS" funnel status; } || echo "Tailscale غير مثبّت."
  echo "السجل: $LOG"; exit 0
fi

if [ "$1" = "--remove" ]; then
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
  rm -f "$PLIST"
  if [ -n "$TS" ]; then "$TS" funnel --bg --https=443 off 2>/dev/null; "$TS" serve --bg --https=$ADMIN_HTTPS off 2>/dev/null; fi
  echo "أُوقف السيرفر الدائم وأُغلقت روابط Tailscale. (النسخة اليومية باقية: scripts/install_daily_backup.command --remove)"
  exit 0
fi

echo "== منار — تثبيت السيرفر الدائم =="
[ -f "$ROOT/data/library.db" ] || { echo "✗ لا يوجد data/library.db. انسخ مجلد data من جهاز المكتبة أولًا (راجع الدليل)."; exit 1; }
"$ROOT/scripts/ensure_venv.sh" || exit 1
echo "تثبيت المتطلبات (waitress)…"
"$ROOT/backend/venv/bin/pip" install --quiet -r "$ROOT/backend/requirements.txt" || { echo "✗ تعذر تثبيت المتطلبات (تحتاج إنترنت)."; exit 1; }

# أي سيرفر قديم شغّال من start_library.command يُغلق أولًا
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
sleep 1
if lsof -iTCP:$LOCAL_PORT -sTCP:LISTEN >/dev/null 2>&1; then
  echo "✗ فيه سيرفر شغّال على $LOCAL_PORT (غالبًا نافذة start_library.command). أغلقه ثم شغّل هذا الملف من جديد."; exit 1
fi

NAME="$(ts_name)"
if [ -z "$NAME" ]; then
  echo "تنبيه: لم أجد Tailscale مسجّل الدخول على هذا الجهاز. السيرفر يشتغل الآن على هذا الجهاز فقط،"
  echo "        وبعد تثبيت Tailscale وتسجيل الدخول شغّل هذا الملف مرة ثانية ليفتح الروابط."
  PUBLIC_URL=""
else
  PUBLIC_URL="https://$NAME/"
fi

CODEX="$(command -v codex 2>/dev/null)"   # the server starts with a short PATH: Codex is named by its full path
[ -n "$CODEX" ] || echo "تنبيه: لم أجد أمر codex. منار تشتغل بالبحث بالكلمات إلى أن يُثبّت Codex ويُسجّل الدخول فيه."
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/caffeinate</string><string>-is</string>
    <string>$PY</string><string>$ROOT/scripts/run_server.py</string>
  </array>
  <key>WorkingDirectory</key><string>$ROOT</string>
  <key>EnvironmentVariables</key><dict>
    <key>LIBRARY_KEEPER_PORT</key><string>$LOCAL_PORT</string>
    <key>LIBRARY_KEEPER_TAILNET_PORT</key><string>$TAILNET_PORT</string>
    <key>LIBRARY_KEEPER_PUBLIC_PORT</key><string>$PUBLIC_PORT</string>
    <key>LIBRARY_KEEPER_PUBLIC_URL</key><string>$PUBLIC_URL</string>
    <key>PYTHONUTF8</key><string>1</string>
    <key>MANAR_CODEX_PATH</key><string>$CODEX</string>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict></plist>
PLIST
"$PY" "$ROOT/scripts/backup_db.py" --reason before-server-install || echo "تنبيه: النسخة الاحتياطية فشلت (راجع backups/backup_log.txt)."
launchctl bootstrap "gui/$(id -u)" "$PLIST" || { echo "✗ تعذر تشغيل السيرفر الدائم."; exit 1; }
echo -n "انتظار السيرفر"
for i in {1..60}; do
  curl -s -o /dev/null "http://127.0.0.1:$PUBLIC_PORT/" && break; echo -n "."; sleep 2
done; echo
curl -s -o /dev/null "http://127.0.0.1:$PUBLIC_PORT/" || { echo "✗ السيرفر لم يرد. اقرأ السجل: $LOG"; exit 1; }
echo "✓ السيرفر شغّال ويرجع تلقائيًا بعد أي إعادة تشغيل."

if [ -n "$NAME" ]; then
  echo "فتح الروابط في Tailscale…"
  "$TS" funnel --bg --https=443 "http://127.0.0.1:$PUBLIC_PORT" || echo "✗ تعذر فتح رابط الزوار (Funnel). إذا ظهر رابط تفعيل فافتحه ووافق، ثم شغّل هذا الملف مرة ثانية."
  "$TS" serve --bg --https=$ADMIN_HTTPS "http://127.0.0.1:$TAILNET_PORT" || echo "✗ تعذر فتح رابط الإدارة (Serve)."
fi

"$ROOT/scripts/install_daily_backup.command" >/dev/null 2>&1 && echo "✓ النسخة الاحتياطية اليومية 03:15 مفعّلة." \
  || echo "تنبيه: لم تُفعّل النسخة اليومية. شغّل scripts/install_daily_backup.command يدويًا."

echo ""
echo "========================================================"
if [ -n "$NAME" ]; then
  echo "  الزوار (ضعه في رمز QR):   https://$NAME/"
  echo "  الإدارة من أجهزتكم:        https://$NAME:$ADMIN_HTTPS/admin"
fi
echo "  الإدارة على هذا الجهاز:   http://127.0.0.1:$LOCAL_PORT/admin"
echo "  الحالة: scripts/install_mac_server.command --status"
echo "========================================================"
