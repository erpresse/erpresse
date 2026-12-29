"""Frame the generated contribution animation for the profile README."""
from pathlib import Path
import re
from xml.etree import ElementTree

folder = Path("dist")
source = (folder / "github-snake-dark.svg").read_text()
palette = dict(cb="#341625", cs="#fff0d9", ce="#24121f", c0="#24121f",
               c1="#72203a", c2="#b32244", c3="#f33751", c4="#ff9079")
for key, color in palette.items():
    source = re.sub(rf"--{key}:[^;}}]+", f"--{key}:{color}", source)
x, y, width, height = map(int, re.search(r'viewBox="([^"]+)"', source)[1].split())
header = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height+48}" viewBox="0 0 {width} {height+48}">
<title>GitHub contributions for erpresse over the past year</title>
<rect width="100%" height="100%" fill="#0d0810"/>
<g fill="#ffebde" font-family="monospace" font-size="21" letter-spacing="3">
<text x="17" y="38">CONTRIBUTIONS</text>
<text x="{width-16}" y="38" text-anchor="end" fill="#ff7885" letter-spacing="1">12 MONTHS</text></g>
"""
result = header + source.replace("<svg ", '<svg y="48" ', 1) + "</svg>"
ElementTree.fromstring(result)
(folder / "night.svg").write_text(result)
