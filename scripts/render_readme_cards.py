#!/usr/bin/env python3
"""Render Akashh28's animated, editorial GitHub profile cards.

The SVGs are self-contained: no JavaScript, external images, or runtime services.
Run with STATIC=1 to disable entrance animations for screenshots.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "contributions.json"
OUT = ROOT / "cards"
USER = "Akashh28"
STATIC = os.getenv("STATIC") == "1"

PAPER = "#F7F5EF"
PAPER_DARK = "#EEEAE0"
INK = "#242722"
MUTED = "#77786F"
LINE = "#DCD8CE"
BLUE = "#3159D8"
RED = "#D65D4A"
YELLOW = "#E6B84D"
PALETTE = ["#E8E6DE", "#C8D3F5", "#91A8EF", "#5C7CE4", BLUE]

PROJECTS = [
    ("PIXELLO", "A platform connecting clients with creative professionals.", "React · Node.js", "https://github.com/Akashh28/pixello", BLUE),
    ("PORTFOLIO", "A personal space for my work, experiments and developer identity.", "HTML · CSS · JavaScript", "https://github.com/Akashh28/portfolioo", RED),
    ("PYTHON CHATBOT", "A beginner-friendly rule-based chatbot built with Python.", "Python", "https://github.com/Akashh28/CodeAlpha_BasicChatbot", YELLOW),
]

def esc(value):
    return escape(str(value), {'"': '&quot;'})

def text(x, y, value, size=14, color=INK, weight=400, family="Arial, sans-serif", extra=""):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{color}" {extra}>{esc(value)}</text>'

def animation_css(delay=0):
    if STATIC:
        return ""
    return f"""
    .intro {{ opacity:0; transform:translateY(16px); animation:rise .85s cubic-bezier(.2,.75,.25,1) {delay}s forwards; }}
    .reveal {{ opacity:0; animation:fade .55s ease-out forwards; }}
    @keyframes rise {{ to {{ opacity:1; transform:translateY(0); }} }}
    @keyframes fade {{ to {{ opacity:1; }} }}
    .shine {{ animation:shine 5s ease-in-out 2s infinite; }}
    @keyframes shine {{ 0%,72%,100% {{ opacity:0; }} 80% {{ opacity:.7; }} }}
    @media(prefers-reduced-motion:reduce) {{ * {{ animation:none!important; opacity:1!important; transform:none!important; }} }}
    """

def shell(width, height, title, delay=0):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">
<title>{esc(title)}</title>
<style>
{animation_css(delay)}
.serif {{ font-family:Georgia, "Times New Roman", serif; }}
.mono {{ font-family:"Courier New", monospace; letter-spacing:.2px; }}
</style>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="18" fill="{PAPER}" stroke="{LINE}"/>
'''

def finish(svg):
    return svg + "</svg>\n"

def load_days():
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    days = {}
    for week in raw.get("weeks", []):
        for item in week.get("contributionDays", []):
            try:
                days[date.fromisoformat(item["date"])] = int(item.get("contributionCount", 0))
            except (KeyError, TypeError, ValueError):
                continue
    for item in raw.get("days", []):
        try:
            days[date.fromisoformat(item["date"])] = int(item.get("count", 0))
        except (KeyError, TypeError, ValueError):
            continue
    return days

def refresh_contributions():
    token = os.getenv("PROFILE_STATS_TOKEN") or os.getenv("GH_TOKEN")
    if not token:
        raise SystemExit("Set the PROFILE_STATS_TOKEN repository secret for contribution refresh.")

    today = date.today()
    start = today - timedelta(days=364)
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays { date contributionCount color weekday }
            }
          }
        }
      }
    }
    """
    variables = {
        "login": USER,
        "from": datetime.combine(start, datetime.min.time(), timezone.utc).isoformat().replace("+00:00", "Z"),
        "to": datetime.combine(today, datetime.max.time(), timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    body = json.dumps({"query": query, "variables": variables}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "User-Agent": "Akashh28-profile-renderer/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        result = json.loads(response.read())
    if result.get("errors"):
        raise SystemExit("GitHub GraphQL error: " + json.dumps(result["errors"]))
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({
        "username": USER,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_contributions": calendar["totalContributions"],
        "weeks": calendar["weeks"],
    }, indent=2) + "\\n", encoding="utf-8")
    print("Updated contribution data from GitHub.")

def metrics(days):
    today = date.today()
    first = today - timedelta(days=364)
    dates = [first + timedelta(days=i) for i in range(365)]
    counts = {d: days.get(d, 0) for d in dates}
    streak = 0
    cursor = today if counts.get(today, 0) else today - timedelta(days=1)
    while counts.get(cursor, 0):
        streak += 1
        cursor -= timedelta(days=1)
    longest = run = 0
    for d in dates:
        run = run + 1 if counts[d] else 0
        longest = max(longest, run)
    months = []
    for offset in range(11, -1, -1):
        year, month = today.year, today.month - offset
        while month <= 0:
            year -= 1
            month += 12
        total = sum(v for d, v in counts.items() if d.year == year and d.month == month)
        months.append((datetime(year, month, 1).strftime("%b"), total))
    busiest = max(dates, key=lambda d: counts[d])
    return {
        "days": counts, "total": sum(counts.values()), "streak": streak,
        "longest": longest, "active": sum(v > 0 for v in counts.values()),
        "months": months, "busiest": busiest, "busiest_count": counts[busiest],
        "first": first, "today": today,
    }

def ascii_avatar():
    """Turn the public GitHub avatar into a compact monochrome text portrait."""
    try:
        from PIL import Image
        request = urllib.request.Request(
            f"https://github.com/{USER}.png?size=240",
            headers={"User-Agent": "Akashh28-profile-renderer/1.0"},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            import io
            img = Image.open(io.BytesIO(response.read())).convert("L")
        img = img.resize((34, 24))
        ramp = " .:-=+*#%@"
        rows = []
        for y in range(img.height):
            row = "".join(ramp[min(len(ramp)-1, pixel * len(ramp) // 256)] for pixel in [img.getpixel((x,y)) for x in range(img.width)])
            rows.append(row)
        return rows
    except Exception:
        return [""] * 24

def render_hero():
    rows = ascii_avatar()
    s = shell(1200, 260, "K Akash — Information Science student and aspiring AI/ML engineer", 0)
    s += '<g class="intro">'
    s += '<rect x="24" y="22" width="310" height="216" rx="12" fill="#EDEAE1"/>'
    for i, row in enumerate(rows):
        s += text(42, 42 + i*7.2, row, 8, INK, 600, "Courier New, monospace")
    s += text(370, 56, "HELLO, I'M", 12, BLUE, 700, "Courier New, monospace")
    s += text(366, 132, "K Akash", 62, INK, 400, 'Georgia, "Times New Roman", serif')
    s += text(370, 170, "Information Science & Engineering", 18, MUTED, 500)
    s += text(370, 202, "Aspiring AI/ML Engineer · Software Developer", 16, INK, 500)
    s += text(370, 232, "Building useful things. Learning in public.", 14, MUTED, 400)
    s += '<path d="M1000 52h140" stroke="' + LINE + '" stroke-width="1"/>'
    s += text(1000, 80, "BASED IN", 10, MUTED, 700, "Courier New, monospace")
    s += text(1000, 103, "INDIA", 17, INK, 700, "Georgia, serif")
    s += text(1000, 153, "FOCUS", 10, MUTED, 700, "Courier New, monospace")
    s += text(1000, 176, "AI / ML", 17, BLUE, 700, "Georgia, serif")
    s += text(1000, 202, "WEB / SOFTWARE", 12, INK, 600, "Courier New, monospace")
    s += '</g>'
    return finish(s)

def render_heatmap(m):
    s = shell(1200, 190, "GitHub contributions in the last year", .45)
    s += '<g class="intro">'
    s += text(34, 38, "GITHUB CONTRIBUTIONS", 11, BLUE, 700, "Courier New, monospace")
    s += text(34, 67, f'{m["total"]:,} contributions', 26, INK, 400, 'Georgia, serif')
    s += text(1145, 65, "LAST 365 DAYS", 10, MUTED, 600, "Courier New, monospace", 'text-anchor="end"')
    first = m["first"]
    monday = first - timedelta(days=first.weekday())
    for i in range(53 * 7):
        day = monday + timedelta(days=i)
        if day < first or day > m["today"]:
            continue
        count = m["days"].get(day, 0)
        level = 0 if count == 0 else min(4, max(1, int(count / max(1, max(m["days"].values())) * 4) + 1))
        x = 35 + ((day - monday).days // 7) * 20
        y = 88 + day.weekday() * 13
        delay = 0 if STATIC else ((day - first).days * .0018)
        s += f'<rect class="reveal" style="animation-delay:{delay:.3f}s" x="{x}" y="{y}" width="14" height="9" rx="2" fill="{PALETTE[level]}"><title>{day.isoformat()}: {count} contributions</title></rect>'
    s += text(35, 184, "LESS", 9, MUTED, 500, "Courier New, monospace")
    for i, color in enumerate(PALETTE):
        s += f'<rect x="{82+i*19}" y="174" width="12" height="9" rx="2" fill="{color}"/>'
    s += text(186, 184, "MORE", 9, MUTED, 500, "Courier New, monospace")
    s += '</g>'
    return finish(s)

def render_monthly(m):
    s = shell(1200, 210, "Monthly GitHub activity and streak statistics", .9)
    s += '<g class="intro">'
    s += text(34, 38, "THE YEAR IN CODE", 11, RED, 700, "Courier New, monospace")
    s += text(34, 68, "Small steps, consistent progress.", 25, INK, 400, 'Georgia, serif')
    stats = [
        ("CURRENT STREAK", f'{m["streak"]} days'),
        ("LONGEST STREAK", f'{m["longest"]} days'),
        ("ACTIVE DAYS", f'{m["active"]} / 365'),
        ("BEST DAY", f'{m["busiest"].strftime("%d %b")} · {m["busiest_count"]}'),
    ]
    for i, (label, value) in enumerate(stats):
        x = 36 + i*285
        s += text(x, 104, label, 9, MUTED, 700, "Courier New, monospace")
        s += text(x, 130, value, 19, INK, 600, 'Georgia, serif')
    maxv = max([v for _,v in m["months"]] + [1])
    chart_x, chart_y, chart_h, bar_w, gap = 38, 151, 34, 72, 20
    for i, (label, value) in enumerate(m["months"]):
        x = chart_x + i*(bar_w+gap)
        h = max(2, chart_h*value/maxv)
        color = BLUE if value == maxv and value > 0 else "#B8C5E8"
        s += f'<rect x="{x}" y="{chart_y+chart_h-h}" width="{bar_w}" height="{h}" rx="3" fill="{color}"/>'
        s += text(x+bar_w/2, 202, label, 9, MUTED, 500, "Courier New, monospace", 'text-anchor="middle"')
    s += '</g>'
    return finish(s)

def render_tile(index, label, subtitle, accent, href):
    s = shell(380, 150, f"{label} — {subtitle}", 1.3 + index*.15)
    s += '<g class="intro">'
    s += f'<rect x="18" y="18" width="344" height="114" rx="10" fill="{PAPER_DARK}"/>'
    s += f'<circle cx="54" cy="56" r="15" fill="{accent}"/>'
    s += text(54, 60, f"0{index}", 10, "#FFFFFF", 700, "Courier New, monospace", 'text-anchor="middle"')
    s += text(82, 57, label, 19, INK, 700, 'Georgia, serif')
    s += text(36, 96, subtitle, 11, MUTED, 500)
    s += text(328, 112, "↗", 22, accent, 700, 'Georgia, serif', 'text-anchor="middle"')
    s += f'<a href="{esc(href)}"><rect x="18" y="18" width="344" height="114" rx="10" fill="transparent"/></a>'
    s += '</g>'
    return finish(s)

def render_project(index, project):
    name, desc, tech, url, accent = project
    s = shell(380, 200, name, 2.0 + index*.15)
    s += '<g class="intro">'
    s += text(24, 35, f"PROJECT / 0{index}", 9, accent, 700, "Courier New, monospace")
    s += text(24, 76, name, 21, INK, 600, 'Georgia, serif')
    words = desc.split()
    lines, line = [], ""
    for word in words:
        candidate = (line + " " + word).strip()
        if len(candidate) > 43:
            lines.append(line); line = word
        else:
            line = candidate
    if line: lines.append(line)
    for i, row in enumerate(lines[:2]):
        s += text(24, 108+i*17, row, 11, MUTED, 400)
    s += f'<rect x="24" y="153" width="220" height="25" rx="12" fill="{PAPER_DARK}"/>'
    s += text(134, 170, tech, 10, INK, 600, "Courier New, monospace", 'text-anchor="middle"')
    s += text(330, 170, "VIEW ↗", 10, accent, 700, "Courier New, monospace", 'text-anchor="middle"')
    s += f'<a href="{esc(url)}"><rect x="255" y="148" width="100" height="34" fill="transparent"/></a>'
    s += '</g>'
    return finish(s)

def write(name, content):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")

def main():
    if not DATA.exists():
        raise SystemExit(f"Missing contribution data: {DATA}")
    m = metrics(load_days())
    write("hero.svg", render_hero())
    write("contributions.svg", render_heatmap(m))
    write("activity.svg", render_monthly(m))
    for i, item in enumerate([
        ("BUILD", "Projects, experiments & practical software", BLUE, "https://github.com/Akashh28?tab=repositories"),
        ("BRAND", "Portfolio, ideas & developer identity", RED, "https://akashh28.github.io/portfolioo/"),
        ("LEARN", "AI / ML · Python · Information Science", YELLOW, "https://github.com/Akashh28"),
    ], 1):
        write(f"tile-{i}.svg", render_tile(i, *item))
    for i, project in enumerate(PROJECTS, 1):
        write(f"repo-0{i}.svg", render_project(i, project))
    print("Rendered hero, contribution graph, monthly chart, three tiles and project cards.")

if __name__ == "__main__":
    main()
