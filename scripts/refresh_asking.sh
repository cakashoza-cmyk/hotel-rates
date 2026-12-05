#!/usr/bin/env bash
# Monthly refresh of Layer 3 (advertised asking rates). Run on a box/laptop with Google Chrome + python3 playwright.
# Not run in GitHub Actions: Cleartrip/Booking may block datacentre IPs, so a headless runner was not relied on.
set -euo pipefail
cd "$(dirname "$0")/.."
export CHROME="${CHROME:-/usr/bin/google-chrome}"
# Pick sample nights ~2 and ~6 weeks out (one weekday = Wed, one weekend = Sat)
python3 - <<'PY' > /tmp/hr_dates.json
import datetime,json
t=datetime.date.today()
def nxt(wd,minday):
    d=t+datetime.timedelta(days=minday)
    while d.weekday()!=wd: d+=datetime.timedelta(days=1)
    return d
ds=[nxt(2,14),nxt(5,14),nxt(2,42),nxt(5,42)]
print(json.dumps([[d.isoformat(),(d+datetime.timedelta(days=1)).isoformat()] for d in ds]))
PY
export OUT_C=1 DATES="$(cat /tmp/hr_dates.json)" BDATES="$(cat /tmp/hr_dates.json)"
rm -rf research/raw/cleartrip research/raw/booking; mkdir -p research/raw/cleartrip research/raw/booking
for w in 0 1 2 3; do OUT=research/raw/cleartrip python3 scripts/collect_cleartrip.py $w 4 10 & done; wait
for w in 0 1 2; do OUT=research/raw/booking python3 scripts/collect_booking.py $w 3 & done; wait
python3 scripts/build_data.py
echo "Now: git add site/data && git commit -m 'Monthly asking-rate refresh' && git push"
