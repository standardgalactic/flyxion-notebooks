#!/usr/bin/env python3
import json, html, re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent.parent
rows=json.loads((ROOT/'data/flyxion-notebooks.json').read_text())
THEMES=['Mathematical Representations and Symbolic Systems','Computational Geometry and Dynamical Systems','Language and Semantic Computation','Generative Visualization and Computational Art','Statistical Mechanics and Synchronization','Continuum Dynamics and Scalar Fields','RSVP Field Theory and Experimental Methods','Cosmology and Quantum Gravity','Active Inference and Unified Control','Recursive Agency and Computational Economics','Ecology and Stigmergic Construction','Epistemic Coherence and Persistent Distinctions','Spherepop Calculus and Process-Native Computing','Continuation, Navigation and Temporal Systems','Unconventional Computing Laboratories','Machine Learning and Computational Exercises']
def category(r):
 p=r['path'].lower(); repo=r['repository'].lower().split('/')[-1]; s=repo+'/'+p
 rules=[(15,r'flash.reluctance|magnetic.fluidic'),(8,r'asymptotic.safety|cosmo_validation'),(9,r'active.inference|unified.control|surprise.minimization'),(10,r'aiyagari|useless_work|decelerationist'),(11,r'stigmergic|eco.logical|ecological|long.horizon'),(12,r'persistent.distinctions|epistemic|intersubjectivity'),(14,r'continuation|temporal.systems|proxy.navigation|hall.of.monitors'),(13,r'spherepop.*spherepop'),(6,r'scalar.fluid|scalar.irruption|spinodal'),(5,r'ising|spectral_coherence|entropy_stress'),(16,r'automl|codespace'),(7,r'rsvp|recursive.agency'),(3,r'freshprompt|text.processing|extract.first.page|mindmap'),(4,r'illustrations|vorticon|interpolated|triangle.nodes|phase.vorticity|shapes'),(2,r'calculus|fourier|torus|rubber.ball'),(1,r'cistercian|possibility.space|music.theory')]
 for n,pat in rules:
  if re.search(pat,s): return n
 return 16
reviewpath=ROOT/'review.json'
review=json.loads(reviewpath.read_text()) if reviewpath.exists() else {}
for r in rows:
 r['key']=r['repository'].lower()+'/'+r['path']; r['category']=category(r)
 if 'surprise-minimization-experiment-01' in r['path']: r['title']='Surprise Minimization – Experiment 01'
 r['title']=r['title'][:160]
 r['status']='unreviewed'
 for override in (review.get('repositories',{}).get(r['repository'].lower(),{}),review.get('notebooks',{}).get(r['key'],{})):
  for k in ('status','title','description','category'):
   if k in override: r[k]=override[k]
 if not isinstance(r['category'],int) or not 1<=r['category']<=len(THEMES): raise ValueError('Invalid category: '+r['key'])
 r['description']=r.get('description','')

def order(r):
 p=r['path'].lower(); rank=0
 if 'asymptotic_safety' in p: rank=1 if 'prerequisites' in p else 2 if '_rg_' in p else 3
 return (r['category'],r['year'],rank,r['repository'].lower(),p)
rows.sort(key=order)
CSS='''*{box-sizing:border-box}body{font:17px/1.55 Georgia,serif;max-width:980px;margin:3rem auto;padding:0 1.3rem;background:#faf9f5;color:#242424}h1{font-size:2.6rem;line-height:1.1}h2{border-bottom:1px solid #bbb;padding-bottom:.4rem;margin-top:2rem}a{color:#164e79}small,.muted{color:#595959;font:13px/1.5 system-ui}article{margin:1rem 0 1.4rem}article p{margin:.25rem 0;overflow-wrap:anywhere}button,input,select{font:14px system-ui;padding:.55rem;border:1px solid #999;border-radius:4px;background:white;color:#222}input[type=search]{width:min(100%,380px)}.controls{display:flex;flex-wrap:wrap;gap:.5rem;margin:1rem 0}textarea{width:100%;min-height:5rem}label{display:block;margin:.3rem 0}details{margin:.5rem 0}footer{border-top:1px solid #aaa;margin-top:3rem;padding-top:1rem}'''
JS=r'''const $=id=>document.getElementById(id);const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let edits=structuredClone(baseReview); if(privateMode){try{edits=JSON.parse(localStorage.getItem('flyxion-review-v1'))||edits}catch(e){}} edits.repositories??={};edits.notebooks??={};
function effective(r){return {...r,...(edits.repositories[r.repository.toLowerCase()]||{}),...(edits.notebooks[r.key]||{})}}
function persist(){try{localStorage.setItem('flyxion-review-v1',JSON.stringify(edits))}catch(e){alert('Browser storage unavailable; export your review before closing.')}}
const statuses=['unreviewed','original','adapted','reference','excluded'];
function opts(a,v){return a.map(x=>`<option ${x===v?'selected':''}>${esc(x)}</option>`).join('')}
function filtered(){let q=$('search').value.toLowerCase(),repo=$('repo').value,year=$('year').value,status=$('status').value;let all=rows.map(effective);return all.filter(r=>(!repo||r.repository===repo)&&(!year||String(r.year)===year)&&(!status||r.status===status)&&[r.title,r.description,r.path,r.repository].join(' ').toLowerCase().includes(q));}
function render(){let mode=$('mode').value,all=rows.map(effective),visible=filtered();if(privateMode)$('bulkfiltered').textContent=`Set ${visible.length} filtered notebooks to selected status`;$('count').textContent=`${visible.length} of ${all.length} notebooks`+(privateMode?` · ${all.filter(r=>r.status!=='unreviewed').length} reviewed`:'');let groups=new Map();for(let r of visible){let k=mode==='year'?String(r.year):String(r.category).padStart(2,'0')+' · '+themes[r.category-1];if(!groups.has(k))groups.set(k,[]);groups.get(k).push(r)}$('entries').innerHTML=[...groups].sort((a,b)=>a[0].localeCompare(b[0])).map(([k,rs])=>`<h2>${esc(k)}</h2>`+rs.map(r=>`<article><a href="${esc(r.url)}">${esc(r.title)}</a> <small>(${r.year})</small><p class="muted">${esc(r.repository)} · ${esc(r.language)} · ${esc(r.status)}</p><p>${esc(r.description)}</p>${privateMode?`<details><summary>Review notebook</summary><small>${esc(r.path)} · ${esc(r.first_author)}</small><label>Status <select data-key="${esc(r.key)}" data-field="status">${opts(statuses,r.status)}</select></label><label>Theme <select data-key="${esc(r.key)}" data-field="category">${themes.map((t,i)=>`<option value="${i+1}" ${i+1===r.category?'selected':''}>${esc(t)}</option>`).join('')}</select></label><label>Title <input data-key="${esc(r.key)}" data-field="title" value="${esc(r.title)}"></label><label>Description <textarea data-key="${esc(r.key)}" data-field="description">${esc(r.description)}</textarea></label></details>`:''}</article>`).join('')).join('')}
for(let id of ['search','mode','repo','year','status'])$(id).addEventListener('input',render);
$('entries').addEventListener('change',e=>{let t=e.target;if(!t.dataset.key)return;let k=t.dataset.key,f=t.dataset.field;edits.notebooks[k]??={};edits.notebooks[k][f]=f==='category'?Number(t.value):t.value;persist();render()});
if(privateMode){$('bulkfiltered').onclick=()=>{let selected=filtered(),status=$('bulkstatus').value;if(!selected.length)return;if(!confirm(`Set ${selected.length} notebooks to ${status}? Existing individual status overrides will be replaced for these notebooks only.`))return;for(let r of selected){edits.notebooks[r.key]??={};edits.notebooks[r.key].status=status}persist();render()};$('bulk').onclick=()=>{let repo=$('repo').value;if(!repo){alert('Select a repository first.');return}if(!confirm('Set repository default? Individual overrides remain.'))return;edits.repositories[repo.toLowerCase()]={...(edits.repositories[repo.toLowerCase()]||{}),status:$('bulkstatus').value};persist();render()};$('export').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(edits,null,2)],{type:'application/json'}));a.download='review.json';a.click();URL.revokeObjectURL(a.href)};$('import').onchange=async e=>{try{let v=JSON.parse(await e.target.files[0].text());if(!v||typeof v!=='object'||Array.isArray(v))throw Error('Invalid review');edits=v;edits.repositories??={};edits.notebooks??={};persist();render()}catch(err){alert(err.message)}}}render();'''
def safejson(v): return json.dumps(v,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
def page(data,private):
 e=html.escape
 repos=''.join(f'<option>{e(x)}</option>' for x in sorted({r['repository'] for r in data}))
 years=''.join(f'<option>{x}</option>' for x in sorted({r['year'] for r in data}))
 bulk='<div class="controls"><select id="bulkstatus">'+''.join(f'<option>{x}</option>' for x in ['unreviewed','original','adapted','reference','excluded'])+'</select><button id="bulk">Set selected repository status</button><button id="bulkfiltered">Set all filtered notebooks to selected status</button><button id="export">Export review.json</button><label>Import review <input id="import" type="file" accept=".json"></label></div>' if private else ''
 return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Flyxion Notebooks</title><style>{CSS}</style><body><h1>Flyxion Notebooks</h1><p>{'Local attribution and editorial review' if private else 'A collection of computational investigations, organized by theme and year.'}</p><div class="controls"><input id="search" type="search" placeholder="Search notebooks" aria-label="Search notebooks"><select id="mode" aria-label="Arrangement"><option value="theme">By theme</option><option value="year">By year</option></select><select id="repo" aria-label="Repository"><option value="">All repositories</option>{repos}</select><select id="year" aria-label="Year"><option value="">All years</option>{years}</select><select id="status" aria-label="Attribution"><option value="">All statuses</option>{''.join(f'<option>{x}</option>' for x in ['unreviewed','original','adapted','reference','excluded'])}</select></div>{bulk}<p id="count" class="muted"></p><main id="entries"></main><footer>Dates indicate earliest recorded Git authorship, not necessarily creation. Notebook links are revision-pinned.</footer><script>const rows={safejson(data)},themes={safejson(THEMES)},privateMode={str(private).lower()},baseReview={safejson(review if private else {})};{JS}</script></body></html>'''
public=[r for r in rows if r['status'] in ('original','adapted')]
(ROOT/'index.html').write_text(page(public,False))
(ROOT/'review.html').write_text(page(rows,True))
(ROOT/'notebooks.json').write_text(json.dumps(public,ensure_ascii=False,indent=2)+'\n')
def md_text(value):
 return re.sub(r'([\\`*_{}\[\]<>])', r'\\\1', ' '.join(str(value or '').split()))

groups=[(i,t,[r for r in public if r['category']==i]) for i,t in enumerate(THEMES,1)]
groups=[(i,t,g) for i,t,g in groups if g]
lines=['# Flyxion Notebooks','','*Computational investigations by Flyxion.*','',
 'This project brings together computational notebooks developed across a collection of independent research repositories. Inspired by the notebook anthology format of Peter Norvig’s Pytudes, it organizes experiments, simulations, mathematical demonstrations, and executable companions to theoretical writing into a single browsable collection.','',
 'The notebooks range from recreational mathematics and generative visualization to field theory, cosmology, active inference, computational economics, and process-native computing. Many are exploratory or pedagogical models rather than empirically validated results.','',
 '[Browse the interactive catalogue](https://standardgalactic.github.io/flyxion-notebooks/) · [Machine-readable inventory](notebooks.json) · [Companion textual corpus](https://github.com/standardgalactic/flyxion-corpus)','','## Collection at a glance','',
 f'**{len(public)} notebooks** across **{len({r["repository"] for r in public})} repositories** and **{len(groups)} thematic sections**.','']
if public:
 lines.extend([f'Earliest recorded Git authorship spans {min(r["year"] for r in public)}–{max(r["year"] for r in public)}.','','## Contents',''])
 for i,t,g in groups:
  anchor=re.sub(r'[^a-z0-9 -]','',f'{i:02d}. {t}'.lower()).replace(' ','-')
  lines.append(f'- [{i:02d}. {t}](#{anchor}) ({len(g)})')
 lines.append('')
for i,t,group in groups:
 lines.extend([f'## {i:02d}. {t}',''])
 for r in group:
  title=md_text(r['title'])
  status=' · adapted' if r['status']=='adapted' else ''
  lines.extend([f'**[{title}]({r["url"]})** ({r["year"]})','',f'*{md_text(r["repository"])} · {md_text(r.get("language","unknown"))}{status}*',''])
  if r.get('description'): lines.extend([md_text(r['description']),''])
if not public: lines.extend(['The catalogue is awaiting attribution review.',''])
lines.extend(['## Provenance and methodology','',
 'The inventory is assembled from Git repository histories and notebook metadata. Titles and descriptions are extracted from notebook Markdown cells, with optional editorial corrections. Identical notebook cell content is grouped using a normalized content hash; distinct developmental versions may remain. Dates indicate earliest recorded Git authorship, not necessarily the date of creation. Links point to specific Git revisions.','',
 'Authorship aliases provide an initial discovery heuristic, followed by editorial review. The published catalogue includes notebooks classified as original or adapted. Inclusion does not certify the correctness of the code, the validity of the mathematical claims, or successful execution of the experiments.','',
 'The catalogue is generated locally from the curated metadata. Notebook code is not executed during indexing, and no language model is required to extract descriptions.',''])
(ROOT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(f'{len(rows)} review candidates; {len(public)} published notebooks')
for i,t in enumerate(THEMES,1): print(f'{i:02d} {sum(r["category"]==i for r in rows):3d} {t}')

