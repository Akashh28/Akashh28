#!/usr/bin/env python3
"""Render the Akashh28 GitHub profile as a coordinated set of animated SVG cards."""
from __future__ import annotations
import base64, json, os, urllib.request, io
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"/"contributions.json"
OUT=ROOT/"cards"
USER="Akashh28"
STATIC=os.getenv("STATIC")=="1"
W=880
PAPER="#f3f3f1"; DEEP="#e2e2de"; INK="#111111"; SOFT="#3a3a3c"; MUTED="#6e6e73"; RULE="#dcdcd7"
BLUE="#2f55ff"; RED="#ef3b2d"; YELLOW="#ffc81a"
SERIF="'Instrument Serif', Georgia, 'Times New Roman', serif"
SANS="Geist, system-ui, -apple-system, sans-serif"
MONO="'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
PROJECTS=[
 ("PIXELLO","A marketplace connecting clients with creative professionals.","React · Node.js","https://github.com/Akashh28/pixello",BLUE),
 ("PORTFOLIO","A personal space for my work, experiments and developer identity.","HTML · CSS · JavaScript","https://github.com/Akashh28/portfolioo",RED),
 ("PYTHON CHATBOT","A lightweight rule-based chatbot built with Python.","Python","https://github.com/Akashh28/CodeAlpha_BasicChatbot",YELLOW),
]
CSS="""
@keyframes rise{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.12)}100%{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes sheen{0%{transform:translateX(-260px) skewX(-20deg)}25%,100%{transform:translateX(460px) skewX(-20deg)}}
.ti{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both}\n.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both}
.f{opacity:0;animation:fade .8s ease-out both}
.g{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .45s ease-out both}
.live{animation:pulse 1.6s ease-in-out infinite}
.sh{animation:sheen 5s ease-in-out infinite}
@media(prefers-reduced-motion:reduce){.r,.f,.g,.p,.live,.sh{animation:none!important;opacity:1!important;transform:none!important}}
"""
def esc(x): return escape(str(x))
def d(t): return f'style="animation-delay:{t:.2f}s"'
def tx(x,y,s,size=14,fill=INK,family=SANS,weight=400,extra=""):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{esc(s)}</text>'

FONT_FILES={"serif":"serif-400.woff.b64","serif-i":"serif-italic.woff.b64","sans":"geist-400.woff.b64","sans-b":"geist-600.woff.b64","mono":"geistmono-400.woff.b64"}
def font_css():
    faces=[]
    specs=[("Instrument Serif","normal",400,"serif"),("Instrument Serif","italic",400,"serif-i"),("Geist","normal",400,"sans"),("Geist","normal",600,"sans-b"),("Geist Mono","normal",400,"mono")]
    for family,style,weight,key in specs:
        encoded=(ROOT/"fonts"/FONT_FILES[key]).read_text(encoding="utf-8").strip()
        faces.append(f"@font-face{{font-family:'{family}';font-style:{style};font-weight:{weight};src:url(data:font/woff;base64,{encoded}) format('woff')}}")
    return "".join(faces)
def svg(w,h,body,label,bottom=12,left=0,right=0):
    if left: body=f'<g transform="translate({left:.3f} 0)">{body}</g>'
    w=w+left+right; h=h+bottom
    css=font_css()+CSS
    if STATIC: css += ".r,.f,.g,.p,.live,.sh{animation:none!important;opacity:1!important;transform:none!important}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}" height="{h}" viewBox="0 0 {w:.3f} {h}" role="img" aria-label="{esc(label)}"><title>{esc(label)}</title><style>{css}</style>{body}</svg>'
def write(name,body,label,bottom=12,left=0,right=0):
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/name).write_text(svg(*body,label,bottom=bottom,left=left,right=right),encoding="utf-8")

def refresh_contributions():
    token=os.getenv("PROFILE_STATS_TOKEN") or os.getenv("GH_TOKEN")
    if not token: raise SystemExit("Missing PROFILE_STATS_TOKEN repository secret.")
    today=date.today(); start=today-timedelta(days=364)
    query="""query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection(from:$from,to:$to){contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    variables={"login":USER,"from":datetime.combine(start,datetime.min.time(),timezone.utc).isoformat().replace("+00:00","Z"),"to":datetime.combine(today,datetime.max.time(),timezone.utc).isoformat().replace("+00:00","Z")}
    req=urllib.request.Request("https://api.github.com/graphql",data=json.dumps({"query":query,"variables":variables}).encode(),headers={"Authorization":f"Bearer {token}","Content-Type":"application/json","User-Agent":"Akashh28-profile-renderer"},method="POST")
    with urllib.request.urlopen(req,timeout=40) as r: result=json.loads(r.read())
    if result.get("errors"): raise SystemExit(json.dumps(result["errors"]))
    cal=result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    DATA.parent.mkdir(parents=True,exist_ok=True)
    DATA.write_text(json.dumps({"total_contributions":cal["totalContributions"],"weeks":cal["weeks"],"generated_at":datetime.now(timezone.utc).isoformat()},indent=2)+"\n",encoding="utf-8")
def load():
    raw=json.loads(DATA.read_text(encoding="utf-8")); days={}
    for week in raw.get("weeks",[]):
        for item in week.get("contributionDays",[]):
            days[date.fromisoformat(item["date"])]=int(item.get("contributionCount",0))
    for item in raw.get("days",[]):
        days[date.fromisoformat(item["date"])]=int(item.get("count",0))
    today=date.today(); first=today-timedelta(days=364)
    dates=[first+timedelta(days=i) for i in range(365)]
    counts={d:days.get(d,0) for d in dates}
    cursor=today if counts.get(today,0) else today-timedelta(days=1); streak=0
    while counts.get(cursor,0): streak+=1; cursor-=timedelta(days=1)
    longest=run=0
    for d in dates:
        run=run+1 if counts[d] else 0; longest=max(longest,run)
    monthly=[]
    for offset in range(11,-1,-1):
        y,m=today.year,today.month-offset
        while m<=0: y-=1; m+=12
        monthly.append((datetime(y,m,1).strftime("%b"),sum(v for d,v in counts.items() if d.year==y and d.month==m)))
    best=max(dates,key=lambda d:counts[d])
    return {"days":counts,"first":first,"today":today,"total":sum(counts.values()),"streak":streak,"longest":longest,"active":sum(v>0 for v in counts.values()),"monthly":monthly,"best":best,"best_count":counts[best]}

def hero():
    h=420
    body=f"""<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
    <g class="f" {d(0)}><rect class="live" x="48" y="49" width="8" height="8" rx="2" fill="{BLUE}"/>{tx(66,57,"INFORMATION SCIENCE & ENGINEERING",12,MUTED,MONO,400,'letter-spacing="1"')}</g>
    <text class="r" {d(.15)} x="44" y="190" font-family="{SERIF}" font-size="116" letter-spacing="-2.5" fill="{INK}">K</text>
    <text class="r" {d(.3)} x="44" y="290" font-family="{SERIF}" font-style="italic" font-size="116" letter-spacing="-2.5" fill="{INK}">Akash</text>
    <g class="r" {d(.55)}>{tx(48,338,"I build useful software, explore AI/ML,",18,SOFT,SANS)}{tx(48,365,"and share what I learn along the way.",18,SOFT,SANS)}</g>
    <g class="f" {d(.8)}>{tx(48,396,"github.com/Akashh28",13,INK,MONO)}<text class="nu" x="208" y="396" font-family="{MONO}" font-size="13" fill="{BLUE}">↗</text></g>
    <g transform="translate(555 72)"><circle cx="115" cy="115" r="112" fill="none" stroke="{RULE}" stroke-width="1"/><circle cx="115" cy="115" r="82" fill="none" stroke="{BLUE}" stroke-width="1.5"/><circle cx="115" cy="115" r="51" fill="{DEEP}"/><path d="M115 0V230M0 115H230" stroke="{RULE}" stroke-width="1"/><circle class="live" cx="115" cy="115" r="7" fill="{BLUE}"/></g>"""
    write("hero.svg",(W,h,body),"K Akash — Information Science student and aspiring AI/ML engineer")

def heatmap(m):
    h=245
    body=f'<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>'
    body+=f'<text x="40" y="52" font-family="{SERIF}" font-size="34" fill="{INK}">Every day, <tspan font-style="italic">in blue</tspan></text>'
    body+=tx(840,48,"REFRESHED DAILY",11,MUTED,MONO,400,'text-anchor="end"')
    first=m["first"]; lead=(first.weekday()+1)%7; cell=12; step=15; gx=44; gy=100
    month_labels=[]; seen=set()
    for i in range(365):
        day=first+timedelta(days=i); k=i+lead; col,row=divmod(k,7)
        if day.day<=7 and (day.year,day.month) not in seen and row==0:
            seen.add((day.year,day.month)); month_labels.append((col,day.strftime("%b")))
        count=m["days"].get(day,0)
        level=0 if count==0 else min(5,1 if count<=5 else 2 if count<=15 else 3 if count<=30 else 4 if count<=50 else 5)
        palette=[DEEP,"#c8d3ff","#94a8ff","#6280ff",BLUE,"#1a3be0"]
        x=gx+col*step; y=gy+row*step
        body+=f'<rect class="p" style="animation-delay:{1+col*.015+row*.02:.2f}s" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{palette[level]}"><title>{day.isoformat()}: {count} contributions</title></rect>'
    for col,label in month_labels: body+=tx(gx+col*step,87,label,10,MUTED,MONO)
    for i,label in enumerate(["S","M","T","W","T","F","S"]): body+=tx(18,gy+i*step+10,label,9,MUTED,MONO)
    body+=tx(40,236,"less",9,MUTED,MONO)
    for i,c in enumerate([DEEP,"#c8d3ff","#94a8ff","#6280ff",BLUE]): body+=f'<rect x="{82+i*17}" y="226" width="11" height="9" rx="2" fill="{c}"/>'
    body+=tx(177,236,"more",9,MUTED,MONO)
    write("heatmap.svg",(W,h,body),"GitHub contribution graph over the last year")

def activity(m):
    h=340; body=f'<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>'
    body+=tx(40,58,"THE LAST 12 MONTHS ON GITHUB",12,MUTED,MONO,400,'letter-spacing="1"')
    body+=f'<text class="r" {d(0)} x="38" y="114" font-family="{SERIF}" font-size="52" fill="{INK}">{m["total"]:,} <tspan font-style="italic">contributions</tspan></text>'
    monthly=m["monthly"]; maxv=max([v for _,v in monthly]+[1]); x0=40; x1=600; base=292; gap=10; bw=(x1-x0-gap*11)/12
    for i,(label,val) in enumerate(monthly):
        x=x0+i*(bw+gap); bh=max(4,round(val/maxv*140)); fill=BLUE if val==maxv and val else ("#c9c9c4" if i==11 else INK)
        body+=f'<rect class="g" style="animation-delay:{.6+i*.07:.2f}s" x="{x:.1f}" y="{base-bh}" width="{bw:.1f}" height="{bh}" rx="4" fill="{fill}"><title>{label}: {val}</title></rect>'
        body+=tx(x+bw/2,base+22,label,11,MUTED,MONO,400,'text-anchor="middle"')
    stats=[(f'{m["streak"]}',"day current streak"),(f'{m["active"]}<tspan fill="#8e8e93"> / 365</tspan>',"days with contributions"),(f'{m["best_count"]}',f'on {m["best"].strftime("%d %b")} · busiest day')]
    for i,(big,small) in enumerate(stats):
        y=112+i*92
        body+=f'<g class="r" {d(1.2+i*.15)}><text x="650" y="{y}" font-family="{SERIF}" font-size="40" fill="{INK}">{big}</text>{tx(650,y+24,small,13,MUTED,SANS)}</g>'
        if i<2: body+=f'<path d="M650 {y+44}H840" stroke="{RULE}"/>'
    write("activity.svg",(W,h,body),"Monthly GitHub activity, streak and active days")

def tile(i,title,color,number,unit,blurb):
    w=W/3-8; h=210; xoffset=4*(i-1); right=8-xoffset
    body=f'<defs><clipPath id="card"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs><g class="ti" {d(.25*i)}><g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{color}"/><rect class="sh" x="-100" y="-10" width="65" height="230" fill="#fff" opacity=".18"/></g>'
    body+=tx(24,38,title,12,"#ffffff",MONO,600,'letter-spacing="1.2"')
    body+=f'<text class="r" {d(.5+.2*i)} x="22" y="112" font-family="{SERIF}" font-size="44" fill="#ffffff">{esc(number)} <tspan font-style="italic" font-size="27">{esc(unit)}</tspan></text>'
    for j,line in enumerate(blurb.split("|")): body+=tx(24,150+j*20,line,14,"#ffffff",SANS,400)
    body+='</g>'
    write(f"tile-{i}.svg",(w,h,body),f"{title}: {blurb}",left=xoffset,right=right)

def section_title():
    body=f'<text x="2" y="46" font-family="{SERIF}" font-size="34" fill="{INK}">What I\\'m <tspan font-style="italic">building</tspan></text>'
    write("title-coding.svg",(W,64,body),"What I'm building",bottom=0)

def project(i,p):
    name,desc,tech,url,accent=p; w=W/3-8; h=176; left=4*(i-1); right=8-left
    words=desc.split(); lines=[]; line=""
    for word in words:
        if line and len(line)+len(word)+1>34: lines.append(line); line=word
        else: line=(line+" "+word).strip()
    if line: lines.append(line)
    body=f'<rect width="{w}" height="{h}" rx="14" fill="{PAPER}"/><g class="r" {d(1.5+i*.12)}><rect x="24" y="30" width="8" height="8" rx="2" fill="{accent}"/>'
    body+=tx(40,39,name,18,INK,SANS,600)
    for j,line in enumerate(lines[:3]): body+=tx(24,72+j*21,line,14,SOFT,SANS)
    body+=f'<path d="M24 {h-34}H{w-24}" stroke="{RULE}"/>'+tx(24,h-12,tech,12,MUTED,MONO)
    body+='</g>'
    write(f"repo-0{i}.svg",(w,h,body),f"{name}: {desc}",left=left,right=right)

def main():
    if os.getenv("SKIP_STATS_REFRESH")!="1": refresh_contributions()
    m=load(); hero(); heatmap(m); activity(m)
    tile(1,"BUILD",BLUE,"03","projects","Projects & practical software|Built one step at a time.")
    tile(2,"BRAND",RED,"01","portfolio","My work, ideas & developer identity|A home for what I create.")
    tile(3,"LEARN",YELLOW,"∞","curiosity","AI / ML · Python · Engineering|Improving every day.")
    section_title()
    for i,p in enumerate(PROJECTS,1): project(i,p)
    print("Rendered the complete editorial profile card set.")
if __name__=="__main__": main()
