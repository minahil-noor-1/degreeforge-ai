"""Generate scoped light-theme overrides from the legacy dark CSS.

The original app used hundreds of literal dark palette colors rather than semantic tokens.
This migration map is intentionally source-driven: new legacy selectors are covered by
rerunning this script after editing index.css. Do not run it on theme-light.css.
The resulting CSS is committed so a local Vite build requires no Python tooling.
"""
from __future__ import annotations
import colorsys
import re
from pathlib import Path
import tinycss2

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'frontend/src/index.css'
TARGET=ROOT/'frontend/src/theme-light.css'
COLOR_RE=re.compile(r'#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})(?![0-9a-fA-F])')

def decode(value:str):
    raw=value[1:]
    if len(raw) in (3,4):raw=''.join(x*2 for x in raw)
    r,g,b=(int(raw[i:i+2],16)/255 for i in (0,2,4))
    alpha=raw[6:8] if len(raw)==8 else None
    h,l,s=colorsys.rgb_to_hls(r,g,b)
    # HSP perceived brightness; unlike HSL this recognizes blue as dark.
    brightness=(.299*r*r+.587*g*g+.114*b*b)**.5
    return h,s,l,brightness,alpha

def accent(h,s):
    if s<.17:return 'neutral'
    if .54<=h<.80:return 'violet'
    if .48<=h<.54:return 'blue'
    if .41<=h<.48:return 'teal'
    if .28<=h<.41:return 'green'
    if .09<=h<.18:return 'amber'
    if h<.09 or h>=.90:return 'red'
    return 'neutral'

def recolor(value:str, prop:str, selector:str)->str:
    h,s,l,b,a=decode(value)
    tone=accent(h,s)
    if prop in ('color','caret-color','text-decoration-color','fill','stroke'):
        if b<.26:return value
        palette={'violet':'#51419c','blue':'#245d98','teal':'#126b70','green':'#13764e','amber':'#795321','red':'#9c3448','neutral':'#344259'}
        result=palette[tone] if s>.27 else ('#26364f' if b>.72 else '#52637c')
        # Colored pill labels remain visible on their corresponding light surfaces.
    elif prop in ('border','border-color','border-top','border-right','border-bottom','border-left','outline','outline-color','border-top-color','border-right-color','border-bottom-color','border-left-color'):
        result={'violet':'#bcb7e7','blue':'#b6cce5','teal':'#a6d9d8','green':'#acdaca','amber':'#e6ceaa','red':'#e9bdbd','neutral':'#d5deeb'}[tone] if (s>.30 and b>.17) else '#d8e1ed'
    elif prop in ('box-shadow','text-shadow','filter'):
        result='#596b8c'
    else:
        if b>.73 and s>.16: return value # retain bright brand and button accents
        if b>.43 and s>.24:
            result={'violet':'#d9d5ff','blue':'#d5e4fa','teal':'#d5f5ee','green':'#d8f5e4','amber':'#f6e8cd','red':'#f8dfdf','neutral':'#e6ebf4'}[tone]
        elif tone=='violet' and s>.24:result='#eae7fd'
        elif tone=='blue' and s>.25:result='#e6edf9'
        elif tone in ('green','teal') and s>.26:result='#e6f6ef'
        elif tone=='red' and s>.26:result='#fff0ed'
        elif tone=='amber' and s>.26:result='#fff3e2'
        elif b>.38:result='#e9eef6'
        elif b<.095:result='#f4f7fc'
        else:result='#ffffff' if any(w in selector.lower() for w in ('card','panel','surface','modal','menu','popover','tooltip','sidebar')) else '#f0f4fa'
    if a:
        # Old translucent overlays were formulated for a near-black surface.
        # More opaque light-theme tints prevent background text bleeding through.
        if prop in ('box-shadow','text-shadow'):return result+'32'
        return result+(a if int(a,16)>150 else 'd4')
    return result

def transform_value(value:str,prop:str,selector:str)->str:
    def replace(match:re.Match):return recolor(match.group(),prop,selector)
    updated=COLOR_RE.sub(replace,value)
    if prop=='color':
        if value.strip()=='white':updated='#25334c'
        if value.strip()=='#fff':updated='#25334c'
    return updated

def process_rule(rule):
    if rule.type=='qualified-rule':
        selectors=tinycss2.serialize(rule.prelude).strip()
        if selectors == ':root': return ''
        # Resolve comma-separated selectors without splitting commas within :is() etc.
        tokens=tinycss2.parse_component_value_list(selectors)
        groups=[];part=[]
        for token in tokens:
            if token.type=='literal' and token.value==',':groups.append(''.join(part).strip());part=[]
            else:part.append(tinycss2.serialize([token]))
        groups.append(''.join(part).strip())
        prefixes=[]
        for item in groups:
            if item.startswith(':root'):prefixes.append(item.replace(':root','html[data-theme="light"]',1))
            elif item.startswith('html'):prefixes.append('html[data-theme="light"]'+item[4:])
            else:prefixes.append('html[data-theme="light"] '+item)
        selector=', '.join(prefixes)
        declarations=tinycss2.parse_declaration_list(rule.content,skip_whitespace=True,skip_comments=True)
        changed=[]
        for d in declarations:
            if d.type!='declaration':continue
            prop=d.lower_name
            if prop.startswith('--'):continue
            raw=tinycss2.serialize(d.value).strip()
            if '#' not in raw and raw not in ('white','black'):continue
            new=transform_value(raw,prop,selector)
            if new!=raw:changed.append(f'{d.name}:{new}{"!important" if d.important else ""};')
        if changed:return selector+'{' + ''.join(changed)+'}'
        return ''
    if rule.type=='at-rule' and rule.content is not None and rule.lower_at_keyword in ('media','supports','container'):
        nested=tinycss2.parse_rule_list(rule.content,skip_whitespace=True,skip_comments=True)
        body='\n'.join(process_rule(r) for r in nested if r)
        return f'@{rule.at_keyword} {tinycss2.serialize(rule.prelude)}{{\n{body}\n}}' if body.strip() else ''
    return ''

s=tinycss2.parse_stylesheet(SOURCE.read_text(),skip_whitespace=True,skip_comments=True)
css='\n'.join(filter(None,(process_rule(r) for r in s)))
TARGET.write_text('''/* Generated light palette for the existing components. Source: scripts/build_light_theme.py. */
html[data-theme="light"]{
 --bg:#f4f7fc;--panel:#ffffff;--panel-2:#f8faff;--panel-3:#edf2fb;
 --stroke:#d6dfed;--stroke-light:#c7d3e5;--text:#25334b;--muted:#596a81;
 --soft:#526681;--violet:#5141b5;--mint:#13775d;--blue:#245f9f;
 color:#25334b;background:#f4f7fc;
}
'''+css+'''
/* Curated contrast and hierarchy refinements for principal application surfaces. */
html[data-theme="light"] body{background:#f4f7fc;color:#25334b}
html[data-theme="light"] .app-main{background:radial-gradient(ellipse at 54% -15%,#e8edff 0,transparent 43%),#f4f7fc}
html[data-theme="light"] .sidebar{background:#ffffff;border-right-color:#dbe3ef}
html[data-theme="light"] .topbar{background:#ffffffef;border-color:#d9e2ef}
html[data-theme="light"] .surface-card{background:#ffffff;border-color:#dbe3ef;box-shadow:0 8px 30px #4356790a}
html[data-theme="light"] .hero-panel{background:radial-gradient(circle at 85% 50%,#e4e6ff 0,transparent 44%),linear-gradient(115deg,#f4f3ff,#ecf2ff);border-color:#d7def5}
html[data-theme="light"] .hero-panel:after{opacity:.12}
html[data-theme="light"] .hero-content h2,html[data-theme="light"] .hero-content p{color:#283750}
html[data-theme="light"] .hero-content h2 em{color:#5a4ca9}
html[data-theme="light"] .progress-orb{background:transparent}
html[data-theme="light"] .v8-copilot-panel,html[data-theme="light"] .df-help-panel{background:#ffffff;color:#26354c}
html[data-theme="light"] .v8-account-menu,html[data-theme="light"] .df-theme-menu{box-shadow:0 22px 65px #1d305333}
html[data-theme="light"] .gradient-type{background:linear-gradient(100deg,#5c45ad,#2369a9,#0b8c78);background-clip:text;-webkit-background-clip:text;color:transparent}
html[data-theme="light"] input,html[data-theme="light"] select,html[data-theme="light"] textarea{color:#263751}
html[data-theme="light"] ::placeholder{color:#61758b;opacity:1}
html[data-theme="light"] .brand-mark{background:linear-gradient(140deg,#8077f0,#4d70d4);color:#fff}
html[data-theme="light"] .v8-account-trigger,html[data-theme="light"] .v8-ask-button{color:#42387e}
html[data-theme="light"] .nav-active{background:#eeeafe!important;color:#4e4498!important}
html[data-theme="light"] .nav-item:not(.nav-active):hover{background:#f2f5fb;color:#2b3b55}
html[data-theme="light"] .p10-cell,html[data-theme="light"] .p10-time,html[data-theme="light"] .p10-day{border-color:#d7e1ed}
html[data-theme="light"] .df-error{background:#fff0ef;color:#a72f37;border-color:#f0c3c1}
html[data-theme="light"] .stat-card,html[data-theme="light"] .p11-metric,html[data-theme="light"] .p10-kpis article{background:#fff;border-color:#d9e2ee}
html[data-theme="light"] .stat-card strong,html[data-theme="light"] .stat-card .stat-top span,html[data-theme="light"] .p11-metric strong{color:#1f2f49}
html[data-theme="light"] .stat-card small,html[data-theme="light"] .stat-card .stat-footer,html[data-theme="light"] .surface-subtitle{color:#51647e}
html[data-theme="light"] .brand-title,html[data-theme="light"] .page-heading h1,html[data-theme="light"] .section-heading h2,html[data-theme="light"] .p11-panel-head h2{color:#22344c}
html[data-theme="light"] .page-heading p,html[data-theme="light"] .p11-panel-head p{color:#526882}
html[data-theme="light"] .sidebar .nav-item{color:#465975}
html[data-theme="light"] .sidebar .nav-item.nav-active{color:#483f95!important}
html[data-theme="light"] .v8-workspace-badge{background:#f5f6ff;border-color:#d7def2}
html[data-theme="light"] .df-top-icon{background:#f3f6fb;color:#3d5170;border-color:#d2ddeb}
html[data-theme="light"] .hero-kicker,html[data-theme="light"] .hero-content p{color:#4b5f7e}
html[data-theme="light"] .p10-event{background:#eef0ff;color:#2b3654;border-color:#b4b7e4;border-left-color:#7668cf}
html[data-theme="light"] .p10-event span,html[data-theme="light"] .p10-event strong{color:#354978}
html[data-theme="light"] .p10-event:hover,html[data-theme="light"] .p10-event.active{background:#e0defb;border-color:#796ece}
html[data-theme="light"] .p10-grid-scroll{background:#f9fbff;border-color:#d5deed}
html[data-theme="light"] .p10-filters select,html[data-theme="light"] .p10-scheduler select,html[data-theme="light"] .p10-scheduler input{background:#fff;color:#263751;border-color:#ccd8e8}
html[data-theme="light"] .p11-table th{background:#edf1fa;color:#405371}
html[data-theme="light"] .p11-table td{color:#35465c;border-color:#dce3ef}
html[data-theme="light"] .p11-room-card{background:#f7f9fe;border-color:#d9e2ee}
html[data-theme="light"] .p11-room-card strong{color:#27364a}
html[data-theme="light"] .rag-document-card,html[data-theme="light"] .p9-semester,html[data-theme="light"] .p10-side>section{background:#fff;border-color:#dae3ef}

''')
print('Output',TARGET, 'bytes',TARGET.stat().st_size,'rules',css.count('html[data-theme='))
