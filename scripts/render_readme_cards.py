#!/usr/bin/env python3
"""Render the Akashh28 GitHub profile as a coordinated set of animated SVG cards."""
from __future__ import annotations
import json, os, urllib.request, io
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
.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both}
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
def svg(w,h,body,label,bottom=12):
    css=CSS
    if STATIC: css += ".r,.f,.g,.p,.live,.sh{animation:none!important;opacity:1!important;transform:none!important}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h+bottom}" viewBox="0 0 {w} {h+bottom}" role="img" aria-label="{esc(label)}"><title>{esc(label)}</title><style>{css}</style>{body}</svg>'
def write(name,body,label,bottom=12):
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/name).write_text(svg(*body,label,bottom=bottom),encoding="utf-8")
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
def avatar_rows():
    try:
        from PIL import Image
        req=urllib.request.Request(f"https://github.com/{USER}.png?size=240",headers={"User-Agent":"Akashh28-profile-renderer"})
        with urllib.request.urlopen(req,timeout=20) as r: im=Image.open(io.BytesIO(r.read())).convert("L")
        im=im.resize((47,30)); ramp=" .:-=+*#%@"
        return ["".join(ramp[min(9,im.getpixel((x,y))*10//256)] for x in range(im.width)) for y in range(im.height)]
    except Exception: return [""]*30
def hero():
    rows=avatar_rows()
    portrait="".join(f'<text class="f" style="animation-delay:{.35+i*.018:.3f}s" x="0" y="{i*8+10}" font-family="{MONO}" font-size="7.5" fill="{INK}" xml:space="preserve">{esc(row)}</text>' for i,row in enumerate(rows))
    body=f"""<rect width="{W}" height="420" rx="14" fill="{PAPER}"/>
    <g class="f" {d(0)}><rect class="live" x="48" y="48" width="8" height="8" rx="2" fill="{BLUE}"/>{tx(66,57,"INFORMATION SCIENCE & ENGINEERING",12,MUTED,MONO,400)}</g>
    <text class="r" {d(.15)} x="44" y="188" font-family="{SERIF}" font-size="112" letter-spacing="-2.5" fill="{INK}">K Akash</text>
    <text class="r" {d(.3)} x="48" y="248" font-family="{SANS}" font-size="20" fill="{SOFT}">I build useful software, explore AI/ML,</text>
    <text class="r" {d(.4)} x="48" y="278" font-family="{SANS}" font-size="20" fill="{SOFT}">and share what I learn along the way.</text>
    <g class="f" {d(.7)}>{tx(48,365,"AI / ML  ·  WEB DEVELOPMENT  ·  SOFTWARE",12,BLUE,MONO,600)}{tx(48,396,"github.com/Akashh28",13,INK,MONO,400)}</g>
    <g transform="translate(535 65)">{portrait}</g>
    <path d="M48 320H832" stroke="{RULE}" stroke-width="1"/>
    <g class="f" {d(.85)}>{tx(690,350,"BASED IN",10,MUTED,MONO,600)}{tx(690,374,"INDIA",18,INK,SERIF,400)}</g>"""
    write("hero.svg",(W,420,body),"K Akash — Information Science student and aspiring AI/ML engineer")
def heatmap(m):
    body=f'<rect width="{W}" height="174" rx="14" fill="{PAPER}"/>'
    body+=tx(40,38,"GITHUB CONTRIBUTIONS",12,BLUE,MONO,600)
    body+=tx(40,72,f'{m["total"]:,} contributions',30,INK,SERIF,400)
    body+=tx(840,68,"LAST 365 DAYS",11,MUTED,MONO,400,'text-anchor="end"')
    start=m["first"]; monday=start-timedelta(days=start.weekday())
    maxv=max(m["days"].values()) or 1
    palette=[DEEP,"#c8d3ff","#94a8ff","#6280ff",BLUE]
    for i in range(53*7):
        day=monday+timedelta(days=i)
        if day<start or day>m["today"]: continue
        count=m["days"].get(day,0); level=0 if count==0 else min(4,max(1,int(count/maxv*4)+1))
        x=40+(day-monday).days//7*15; y=88+day.weekday()*11
        body+=f'<rect class="p" style="animation-delay:{(day-start).days*.001:.3f}s" x="{x}" y="{y}" width="10" height="8" rx="2" fill="{palette[level]}"><title>{day.isoformat()}: {count} contributions</title></rect>'
    body+=tx(40,169,"LESS",9,MUTED,MONO)+''.join(f'<rect x="{95+i*17}" y="159" width="11" height="8" rx="2" fill="{c}"/>' for i,c in enumerate(palette))+tx(190,169,"MORE",9,MUTED,MONO)
    write("contributions.svg",(W,174,body),"GitHub contributions over the last year")
def activity(m):
    h=340; body=f'<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>'
    body+=tx(40,45,"THE LAST 12 MONTHS ON GITHUB",12,MUTED,MONO,500)
    body+=f'<text class="r" {d(0)} x="38" y="105" font-family="{SERIF}" font-size="49" fill="{INK}">{m["total"]:,} <tspan font-style="italic">contributions</tspan></text>'
    maxv=max([v for _,v in m["monthly"]]+[1]); x0=40; base=292; bw=38; gap=9
    for i,(label,val) in enumerate(m["monthly"]):
        x=x0+i*(bw+gap); bh=max(3,125*val/maxv)
        fill=BLUE if val==maxv and val>0 else ("#c9c9c4" if i==11 else INK)
        body+=f'<rect class="g" style="animation-delay:{.6+i*.07:.2f}s" x="{x}" y="{base-bh}" width="{bw}" height="{bh}" rx="3" fill="{fill}"><title>{label}: {val}</title></rect>'
        body+=tx(x+bw/2,316,label,10,MUTED,MONO,400,'text-anchor="middle"')
    stats=[(f'{m["streak"]}',"current streak · days"),(f'{m["longest"]}',"longest streak · days"),(f'{m["active"]} / 365',"days with contributions"),(f'{m["best_count"]}',f'on {m["best"].strftime("%d %b")} · busiest day')]
    for i,(big,small) in enumerate(stats):
        y=130+i*53
        body+=f'<g class="r" {d(1.2+i*.12)}>{tx(650,y,big,31,INK,SERIF)}{tx(650,y+20,small,12,MUTED,SANS)}</g>'
        if i<3: body+=f'<path d="M650 {y+31}H840" stroke="{RULE}"/>'
    write("activity.svg",(W,h,body),"Monthly GitHub activity, streak and active days")
def tile(i,title,color,number,unit,blurb):
    w=880/3-8; h=210
    body=f'<defs><clipPath id="clip"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs><g class="r" {d(.2*i)}><g clip-path="url(#clip)"><rect width="{w}" height="{h}" fill="{color}"/><rect class="sh" x="-100" y="-10" width="65" height="230" fill="#ffffff" opacity=".18"/></g>'
    body+=tx(24,38,title,12,"#ffffff",MONO,600)
    body+=f'<text class="r" {d(.4+.2*i)} x="22" y="112" font-family="{SERIF}" font-size="48" fill="#ffffff">{esc(number)} <tspan font-style="italic" font-size="26">{esc(unit)}</tspan></text>'
    for j,line in enumerate(blurb.split("|")): body+=tx(24,153+j*21,line,13,"#ffffff",SANS,400)
    body+='</g>'
    write(f"tile-{i}.svg",(int(w),h,body),f"{title}: {blurb}",bottom=12)
def project(i,p):
    name,desc,tech,url,accent=p; w=880/3-8; h=176
    words=desc.split(); lines=[]; line=""
    for word in words:
        if line and len(line)+len(word)+1>34: lines.append(line); line=word
        else: line=(line+" "+word).strip()
    if line: lines.append(line)
    body=f'<rect width="{w}" height="{h}" rx="14" fill="{PAPER}"/><g class="r" {d(1.5+i*.12)}><rect x="24" y="27" width="8" height="8" rx="2" fill="{accent}"/>'
    body+=tx(43,38,name,17,INK,SANS,600)
    for j,line in enumerate(lines[:2]): body+=tx(24,75+j*20,line,13,SOFT,SANS)
    body+=f'<path d="M24 130H{w-24}" stroke="{RULE}"/>'+tx(24,155,tech,11,MUTED,MONO)
    body+=tx(w-24,155,"VIEW ↗",11,accent,MONO,600,'text-anchor="end"')+'</g>'
    write(f"repo-0{i}.svg",(int(w),h,body),f"{name}: {desc}")
def main():
    if os.getenv("SKIP_STATS_REFRESH")!="1": refresh_contributions()
    m=load(); hero(); heatmap(m); activity(m)
    tile(1,"BUILD",BLUE,"03","projects","Experiments & practical software|Built one step at a time.")
    tile(2,"BRAND",RED,"01","portfolio","My work, ideas & developer identity|A home for what I create.")
    tile(3,"LEARN",YELLOW,"∞","curiosity","AI / ML · Python · Engineering|Improving every day.")
    for i,p in enumerate(PROJECTS,1): project(i,p)
    print("Rendered the complete editorial profile card set.")
if __name__=="__main__": main()
