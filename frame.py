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

# Outlined Outfit glyphs keep labels aligned in SVG image viewers.
glyphs = json.loads(Path(__file__).with_name("letters.json").read_text())

def label(value, x, center, height, color, tracking=1, anchor="left"):
    value = value.upper()
    scale = height / glyphs["H"][1][3]
    pen = -glyphs[value[0]][1][0]
    paths = []
    for char in value:
        advance, bounds, shape = glyphs[char]
        if shape:
            paths.append(f'<path transform="translate({pen:.1f})" d="{shape}"/>')
        right = pen + bounds[2]
        pen += advance + tracking / scale
    width = right * scale
    if anchor == "right":
        x -= width
    if anchor == "center":
        x -= width/2
    transform = f"translate({x:.2f} {center+height/2}) scale({scale:.7f} -{scale:.7f})"
    return f'<g fill="{color}" transform="{transform}"><title>{value}</title>{"".join(paths)}</g>',width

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
    number, caption = heading.split(" ",1)
    left = pad+2
    number_svg, number_width = label(number,left,35,27,"#ffaba8",0.6)
    caption_svg,_ = label(caption,left+number_width+14,35,17,"#fff1df",1.9)
    date_svg,_ = label("LAST ACTIVE   "+latest,1000-left,35,15,"#f1dce4",1.4,"right") if latest else ("",0)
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
{number_svg}{caption_svg}{date_svg}"""]
    for i,(day,count,level) in enumerate(days,offset):
        col,row=divmod(i,7)
        x,y=pad+col*17+2,68+row*17
        if day.day == 1 and x < 1000-pad-33:
            out.append(label(day.strftime("%b"),x,214,13,"#c6b6cb",1.2)[0])
        if use_snapshot and day in covered:
            level=baseline[day]
        out.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="3" fill="{palette[level]}"><title>{day}</title></rect>')
        if level:
            delay=6-col*4/cols
            out.append(f'<rect class="halo" opacity="0" style="animation-delay:-{delay:.2f}s" x="{x-1}" y="{y-1}" width="15" height="15" rx="4" fill="none" stroke="#ffe0bf" stroke-width="1.5"/>')
    out.append('</svg>')
    svg="\n".join(out)
    ElementTree.fromstring(svg)
    return svg

if __name__ == "__main__":
    calendar = json.load(sys.stdin)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    folder=Path("dist")
    folder.mkdir(exist_ok=True)
    (folder/"activity.svg").write_text(render(calendar),encoding="utf-8")
