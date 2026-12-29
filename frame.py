"""Render GitHub's contributionCalendar without hiding active days."""
from datetime import date
from pathlib import Path
import json
import sys

colors = dict(NONE="#271521", FIRST_QUARTILE="#a1264b", SECOND_QUARTILE="#e23b58",
              THIRD_QUARTILE="#ff756b", FOURTH_QUARTILE="#ffce9d")
calendar = json.load(sys.stdin)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
days = sorted((date.fromisoformat(d["date"]), int(d["contributionCount"]), colors[d["contributionLevel"]])
              for week in calendar["weeks"] for d in week["contributionDays"])
start = days[0][0]
end = days[-1][0]
if len(days) < 365 or (end-start).days+1 != len(days):
    raise ValueError("Incomplete contribution calendar")
total = sum(n for _, n, _ in days)
last = max((d for d, n, _ in days if n), default=None)
label = f"LAST ACTIVE  {last:%d %b}".upper() if last else "NO ACTIVITY"
offset = (start.weekday()+1)%7
width = ((len(days)+offset+6)//7)*16+40
out = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="218" viewBox="0 0 {width} 218">
<title>{total} GitHub contributions through {end}</title>
<rect width="100%" height="100%" fill="#0d0810"/>
<g font-family="monospace" font-size="21" fill="#ffebde">
<text x="21" y="34" letter-spacing="1">{total:,} CONTRIBUTIONS</text>
<text x="{width-21}" y="34" text-anchor="end" fill="#ff8c90">{label}</text>"""]
for i,(day,count,color) in enumerate(days,offset):
    col,row = divmod(i,7)
    x,y = 22+16*col,49+16*row
    if day.day == 1 and x < width-51:
        out.append(f'<text x="{x}" y="195" fill="#d9b4be" font-size="17">{day:%b}</text>')
    out.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{color}"><title>{day} / {count}</title></rect>')
out.append("</g></svg>")
Path("dist").mkdir(exist_ok=True)
Path("dist/calendar.svg").write_text("\n".join(out), encoding="utf-8")
