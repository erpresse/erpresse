"""Merge an approved activity snapshot with subsequent public GitHub activity."""
from datetime import date
from pathlib import Path
import json
import sys
from xml.etree import ElementTree

# The screenshot contains intensities and an overall total, not daily counts.
# Only aggregate activity is used. Never request private repository information.
snapshot = date(2026, 12, 29)
snapshot_total = 62
levels = {
    "05-14":1, "05-15":1, "05-23":2, "05-28":1, "06-09":1, "06-20":1,
    "06-24":2, "07-05":2, "08-21":1, "12-15":1, "12-23":1, "12-25":1,
    "12-26":2, "12-27":4, "12-28":2, "12-29":3,
}
baseline = {date.fromisoformat("2026-"+k):v for k,v in levels.items()}
public_at_capture = 26
palette = ["#201d31", "#9d385d", "#ec587c", "#ff947f", "#ffdbab"]
scale = ["NONE","FIRST_QUARTILE","SECOND_QUARTILE","THIRD_QUARTILE","FOURTH_QUARTILE"]

def render(calendar):
    days = sorted((date.fromisoformat(d["date"]), int(d["contributionCount"]), scale.index(d["contributionLevel"]))
                  for week in calendar["weeks"] for d in week["contributionDays"])
    start,end = days[0][0],days[-1][0]
    if len(days)<365 or (end-start).days+1 != len(days):
        raise ValueError("Incomplete calendar")
    visible = {d for d,n,_ in days if n}
    # If GitHub starts reporting the previously hidden dates, defer to it.
    covered = {d for d in baseline if start <= d <= end}
    use_snapshot = bool(covered-visible)
    total = sum(n for _,n,_ in days)
    active = visible | covered
    if use_snapshot:
        active_total = snapshot_total + total - public_at_capture
        # The exact rolling total is unknowable when snapshot days start expiring.
        if len(covered) != len(baseline) or total < public_at_capture:
            heading = f"{len(active)} active days"
        else:
            heading = f"{active_total:,} contributions"
    else:
        heading = f"{total:,} contributions"
    offset = (start.weekday()+1)%7
    cols = (len(days)+offset+6)//7
    pad = (1000-cols*17)//2
    latest = f"{max(active):%d %b %Y}" if active else ""
    out = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="250" viewBox="0 0 1000 250">
<title>{heading} through {end}</title>
<style>
@keyframes glow{{0%,72%,100%{{opacity:0}}84%{{opacity:.85}}}}
@keyframes scan{{from{{transform:translateX(-1040px)}}to{{transform:translateX(1040px)}}}}
@media (prefers-reduced-motion:no-preference){{
.beam{{animation:scan 11s linear infinite}}
.halo{{animation:glow 6s ease infinite}}
}}
</style>
<defs><linearGradient id="shine"><stop stop-color="#ffabb0" stop-opacity="0"/><stop offset=".5" stop-color="#ffabb0" stop-opacity=".85"/><stop offset="1" stop-color="#ffabb0" stop-opacity="0"/></linearGradient></defs>
<rect width="1000" height="250" fill="#090a15"/>
<path stroke="#413047" d="M{pad} 0H{1000-pad}"/>
<rect class="beam" x="378" y="0" width="244" height="2" fill="url(#shine)"/>
<text x="{pad}" y="44" font-family="Georgia,serif" font-size="32" fill="#fff1df">{heading}</text>
<text x="{1000-pad}" y="43" text-anchor="end" font-family="monospace" font-size="18" letter-spacing="1" fill="#ffaba8">LAST ACTIVE  {latest.upper()}</text>
<g font-family="monospace" font-size="18" fill="#c6b6cb">"""]
    for i,(day,count,level) in enumerate(days,offset):
        col,row=divmod(i,7)
        x,y=pad+col*17+2,68+row*17
        if day.day == 1 and x < 1000-pad-33:
            out.append(f'<text x="{x}" y="218">{day:%b}</text>')
        if use_snapshot and day in covered:
            level=baseline[day]
        out.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="3" fill="{palette[level]}"><title>{day}</title></rect>')
        if level:
            delay=6-col*4/cols
            out.append(f'<rect class="halo" opacity="0" style="animation-delay:-{delay:.2f}s" x="{x-1}" y="{y-1}" width="15" height="15" rx="4" fill="none" stroke="#ffe0bf" stroke-width="1.5"/>')
    out.append('</g></svg>')
    svg="\n".join(out)
    ElementTree.fromstring(svg)
    return svg

if __name__ == "__main__":
    calendar = json.load(sys.stdin)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    folder=Path("dist")
    folder.mkdir(exist_ok=True)
    (folder/"activity.svg").write_text(render(calendar),encoding="utf-8")
