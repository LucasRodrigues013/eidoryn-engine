"""Engine 6 presentation V3 candidate. Offline, escaped, read-only HTML.
Source prose remains byte-identical; display formatting is reversible via tokens.
No external assets, hidden director packet, selection, save or campaign mutation.
"""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import json
import re
from .core import require, nonempty, exact_keys
from .engine6 import text_hash
from . import story

PALETTE={"background":"#151515","surface":"#211e19","gold":"#BCA168",
         "ink":"#EFE5CD","muted":"#C8BEAC","ornament":"#514739","focus":"#E8C878"}
CSS="""*{box-sizing:border-box}html{color-scheme:dark}body{margin:0;background:#151515;color:#EFE5CD;font:1rem/1.7 system-ui,sans-serif}
main{max-width:76rem;margin:auto;padding:clamp(1rem,4vw,3rem)}.book{text-align:center;border-bottom:1px solid #514739;padding:2rem 0}
.brand{font:700 clamp(2rem,7vw,3.8rem)/1.2 Georgia,serif;letter-spacing:.12em;color:#BCA168;overflow-wrap:anywhere}
.subtitle,.eyebrow{color:#BCA168;letter-spacing:.08em}.chapter-title{font:400 clamp(1.6rem,4vw,2.5rem)/1.3 Georgia,serif}
h2,h3{font:600 1.3rem/1.4 Georgia,serif;color:#BCA168}h3{font-size:1.15rem}
.hud{font-size:.95rem;color:#C8BEAC;overflow-wrap:anywhere}.reading{max-width:68ch;margin:2rem auto}
.prose{font:1.15rem/1.85 Georgia,'Times New Roman',serif;white-space:pre-wrap;overflow-wrap:anywhere;margin:0}
.scene{margin:2.2rem 0;border:0;border-top:1px solid #514739}.dialogue{margin:0}
.choices{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;padding:0;list-style:none}
.choice{border:1px solid #BCA168;border-radius:.65rem;padding:1rem;background:#211e19;overflow-wrap:anywhere}
.choice h3{margin-top:0}.choice dt{font-weight:600;color:#BCA168}.choice dd{margin:0 0 .65rem}
details{border-top:1px solid #514739;padding:1rem 0}summary{cursor:pointer;min-height:44px;padding:.5rem 0;color:#BCA168}
summary:focus-visible,a:focus-visible{outline:3px solid #E8C878;outline-offset:4px}
.skip{position:absolute;left:.5rem;top:-10rem;background:#211e19;color:#EFE5CD;padding:.75rem}.skip:focus{top:.5rem}
.state,.receipt{font-size:.9rem;color:#C8BEAC;overflow-wrap:anywhere}.receipt{border-top:1px solid #514739;margin-top:2rem;padding-top:.8rem}
@media(max-width:42rem){.choices{grid-template-columns:1fr}.prose{font-size:1.05rem;line-height:1.8}.brand{letter-spacing:.07em}}
@media print{body{background:white;color:black}main{padding:0}.book,.scene,.receipt,details{border-color:#777}.brand,h2,h3,.hud,.subtitle,.eyebrow,.state,.receipt,.choice dt,summary{color:#222}.choice{background:white;border-color:#777}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto;animation:none;transition:none}}"""

def contrast(foreground,background):
    def lum(c):
        require(re.fullmatch(r"#[0-9a-fA-F]{6}",c) is not None,"Invalid color")
        rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
        rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
        return sum(v*w for v,w in zip(rgb,(.2126,.7152,.0722)))
    a,b=sorted((lum(foreground),lum(background)))
    return (b+.05)/(a+.05)

def contrast_report():
    pairs=[(a,b) for a in ("ink","gold","muted","focus") for b in ("background","surface")]
    return {a+"_"+b:round(contrast(PALETTE[a],PALETTE[b]),3) for a,b in pairs}

def tokenize(prose):
    nonempty(prose);out=[]
    for raw in prose.splitlines(keepends=True):
        s=raw.rstrip("\r\n");trim=s.strip();kind="prose";display=raw
        if re.fullmatch(r"\s*(?:\*\*\*|---)\s*",s):
            kind="divider";display=""
        elif re.match(r"^#{1,6}\s+",s):
            kind="heading";display=re.sub(r"^#{1,6}\s+","",s)
        elif re.match(r"^\s*\*?(?:\d{1,2}\s+de\s+\S+\s+de\s+\d+\b|\d{1,2}(?:h|:)\d{2}\b)",s) and ("·" in s or "›" in s):
            kind="hud";display=trim.strip("*")
        elif trim.startswith("—"):kind="dialogue"
        out.append({"kind":kind,"raw":raw,"display":display})
    require("".join(t["raw"] for t in out)==prose,"Source reconstruction failed")
    return out

def _anchor(anchor):
    exact_keys(anchor,("fictional_date","local_time","location"),("day","season"))
    for k in ("fictional_date","location"):nonempty(anchor[k])
    require(anchor["local_time"] is None or re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",anchor["local_time"]) is not None,"Invalid clock")
    bits=[anchor["fictional_date"],anchor["local_time"] or "Horário não identificado"]
    if anchor.get("season"):bits.append(nonempty(anchor["season"]))
    if anchor.get("day") is not None:
        require(type(anchor["day"]) is int and anchor["day"]>=1,"Invalid journey day");bits.append("Dia "+str(anchor["day"]))
    return " · ".join(bits)+" — "+anchor["location"]

def model(chapter,title,prose,source_sha256,opening,closing,menu,player_panel=None,receipt=None):
    require(re.fullmatch(r"cap[0-9]{3,}",chapter) is not None,"Invalid chapter")
    nonempty(title);require(text_hash(prose)==source_sha256,"Prose hash mismatch")
    require(menu.get("basis_sha256")==source_sha256 and menu.get("selected") is None and menu.get("free_action") is True,"Menu mismatch")
    story.validate_new_options(menu["options"])
    require(menu["status"]==("PROPOSTA_NAO_SELECIONADA" if menu["options"] else "CONTINUATION_AUTHORIZED"),"Invalid menu status")
    if not menu["options"]:nonempty(menu.get("authorization_literal"))
    panel=player_panel if player_panel is not None else {"inventory":[],"characters":[],"state":None}
    exact_keys(panel,("inventory","characters","state"))
    require(isinstance(panel["inventory"],list) and isinstance(panel["characters"],list),"Explicit player panel required")
    for x in panel["inventory"]:nonempty(x)
    for x in panel["characters"]:
        exact_keys(x,("name","description"));nonempty(x["name"]);nonempty(x["description"])
    if panel["state"] is not None:nonempty(panel["state"])
    if receipt is not None:
        exact_keys(receipt,("chapter","status","head_sha256","canon_advanced"))
        require(receipt["chapter"]==chapter and receipt["canon_advanced"] is False and receipt["status"]=="VALIDATED_FOR_GIT_COMMIT","Invalid receipt")
        require(re.fullmatch(r"[0-9a-f]{64}",receipt["head_sha256"]) is not None,"Invalid receipt digest")
    return {"chapter":chapter,"title":title,"source_sha256":source_sha256,"tokens":tokenize(prose),
            "opening":_anchor(opening),"closing":_anchor(closing),"options":menu["options"],
            "free_action":True,"panel":panel,"receipt":receipt,"classification":"READ_ONLY_PREVIEW",
            "semantic_balance_review_required":True}

def render(m):
    h=escape
    out=['<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
         '<meta name="referrer" content="no-referrer"><title>EIDORYN — '+h(m["title"])+'</title><style>'+CSS+'</style></head><body>',
         '<a class="skip" href="#chapter">Ir para a narrativa</a><main><header class="book">',
         '<div class="eyebrow">✦ LIVRO I ✦</div><div class="brand">EIDORYN</div><div class="subtitle">A SEXTA LEI</div>',
         '<p><em>O Viajante que Não Foi Prometido</em></p></header><article id="chapter" class="reading">',
         '<h1 class="chapter-title">Capítulo '+str(int(m["chapter"][3:]))+' — '+h(m["title"])+'</h1>',
         '<p class="hud" aria-label="Abertura">'+h(m["opening"])+'</p>']
    # Preserve literal visible prose, including whitespace; chapter title already rendered.
    expected_title="Capítulo "+str(int(m["chapter"][3:]))+" — "+m["title"]
    for i,t in enumerate(m["tokens"]):
        k=t["kind"];display=h(t["display"])
        if k=="heading" and i==0 and t["display"]==expected_title:continue
        if k=="divider":out.append('<hr class="scene">')
        elif k=="heading":out.append('<h2>'+display+'</h2>')
        elif k=="hud":out.append('<p class="hud">'+display+'</p>')
        else:out.append('<div class="prose'+(' dialogue' if k=="dialogue" else '')+'">'+display+'</div>')
    out.extend(['<footer><p class="hud" aria-label="Encerramento">'+h(m["closing"])+'</p></footer></article>',
                '<section aria-labelledby="choice-title"><h2 id="choice-title">Próximos caminhos</h2>'])
    if m["options"]:
        out.append('<ol class="choices">')
        for i,o in enumerate(m["options"],1):
            out.append('<li class="choice"><h3>Opção '+str(i)+'</h3><p>'+h(o["intent"])+'</p><dl>'+
                       ''.join('<dt>'+label+'</dt><dd>'+h(o[key])+'</dd>' for label,key in (("Oportunidade","gain"),("Risco","risk"),("Possível consequência","consequence")))+'</dl></li>')
        out.append('</ol>')
    else:out.append('<p>Continuação autorizada registrada; nenhuma nova bifurcação.</p>')
    out.append('<p><strong>Ação livre:</strong> descreva sua intenção no chat. Prévia de leitura; nenhuma opção executada.</p></section>')
    p=m["panel"]
    if p["state"] is not None:out.append('<details><summary>Estado atual</summary><p class="state">'+h(p["state"])+'</p></details>')
    if p["inventory"]:out.append('<details><summary>Inventário conhecido</summary><ul>'+''.join('<li>'+h(x)+'</li>' for x in p["inventory"])+'</ul></details>')
    if p["characters"]:out.append('<details><summary>Personagens conhecidos</summary>'+''.join('<h3>'+h(x["name"])+'</h3><p>'+h(x["description"])+'</p>' for x in p["characters"])+'</details>')
    r=m["receipt"]
    if r:out.append('<footer class="receipt">Recibo verificado no checkout · '+h(r["status"])+' · HEAD '+h(r["head_sha256"][:12])+' · sem promoção canônica.</footer>')
    else:out.append('<footer class="receipt">Prévia sem recibo verificado; nenhum salvamento declarado.</footer>')
    return "".join(out)+'</main></body></html>'

def from_campaign(root):
    from . import github_store as g, guardian
    g.verify(root);head,_,_,snap,menu,raw=g.load_head(root)
    def anchor(scene,day=None,season=None):
        return {"fictional_date":scene["fictional_date"],"local_time":scene["local_time"],"location":scene["location"],"day":day,"season":season}
    timing=snap["episode_timing"];closing=snap["last_scene"];opening=timing["opening"]
    end_day=snap["chapter"]["narrative_day_index"]
    start_day=end_day-(guardian.scene_minute(closing)//1440-guardian.scene_minute(opening)//1440)
    # Only explicit player-facing snapshot fields; never pass director dossiers or runtime internals.
    delta=snap["inventory_and_economy"]["current_delta"]
    panel={"inventory":list(delta["wearing"])+list(delta["carrying"]),
           "characters":[{"name":x["name"],"description":x["role"]} for x in snap["characters"] if isinstance(x.get("role"),str) and x["role"].strip()],
           "state":closing["protagonist_state"]}
    ref=g.RECEIPTS+snap["chapter"]["id"]+".json";r=g.obj(root,ref)
    require(r["head_sha256"]==head["head_sha256"],"Receipt/head mismatch")
    receipt={k:r[k] for k in ("chapter","status","head_sha256","canon_advanced")}
    return model(snap["chapter"]["id"],snap["chapter"]["title"],raw.decode("utf-8"),head["resume_cursor"]["prose"]["sha256"],
                 anchor(opening,start_day,snap["chapter"]["fictional_calendar"].get("season")),
                 anchor(closing,end_day,None),menu,panel,receipt)

def summary(root):
    m=from_campaign(root);html=render(m);ratios=contrast_report()
    require(all(v>=4.5 for v in ratios.values()),"Text contrast below target")
    require(text_hash("".join(t["raw"] for t in m["tokens"]))==m["source_sha256"],"Source changed")
    return {"status":"DESIGN_SHADOW_READY","chapter":m["chapter"],"source_sha256":m["source_sha256"],
            "html_sha256":text_hash(html),"contrast":ratios,"choices":len(m["options"]),
            "campaign_changed":False,"browser_review_required":True,"accessibility_certified":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");p.add_argument("--output")
    a=p.parse_args()
    if a.output:
        dest=Path(a.output).resolve();require(not dest.is_relative_to(Path(a.root).resolve()),"Output must be outside campaign checkout")
        with dest.open("x",encoding="utf-8") as f:f.write(render(from_campaign(a.root)))
    print(json.dumps(summary(a.root),ensure_ascii=False))
