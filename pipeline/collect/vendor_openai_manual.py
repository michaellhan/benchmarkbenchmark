"""Curated transcriptions of OpenAI numbers that are not machine-readable on openai.com (PDF tables, inline text)
-> pipeline/collect/vendor_manual/openai_manual.csv. Re-runnable offline; gpt-oss values are read from the PDF text
extract in data/raw/vendor_openai/pdf_text/ (made with pypdf by pipeline/collect/vendor_pdf2txt.py)."""
import csv, re, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from vendor_common import COLUMNS, model_org
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
S = str(ROOT / 'data/raw/vendor_openai/pdf_text') + '/'
rows=[]
def add(model, bench, value, setting, url, date, notes='', metric='accuracy', scale='fraction', subset='', n='', org=None):
    o = org or model_org(model)
    vend = 1 if o == 'OpenAI' else 0
    if not vend:
        notes = (notes + '; ' if notes else '') + 'reported by OpenAI about competitor'
    rows.append(dict(source='vendor_openai', model_raw=model, model_org=o, benchmark_raw=bench, subset=subset, metric=metric,
                     value=value, scale=scale, stderr='', n_items=n, setting=setting, eval_date=date, vendor_reported=vend,
                     source_url=url, notes=notes))
P=lambda x: round(x/100, 6)

# ---- GPT-4 Technical Report, Table 2 (p.7) and Table 1 (p.5)
U='https://arxiv.org/pdf/2303.08774v6'; D='2023-03-14'
t2=[('MMLU','5-shot',86.4,70.0),('HellaSwag','10-shot',95.3,85.5),('AI2 Reasoning Challenge (ARC)','25-shot; Challenge set',96.3,85.2),
    ('WinoGrande','5-shot',87.5,81.6),('HumanEval','0-shot',67.0,48.1),('DROP','3-shot',80.9,64.1),('GSM-8K','5-shot chain-of-thought (GPT-4); 5-shot (GPT-3.5)',92.0,57.1)]
for b,s,g4,g35 in t2:
    met='f1' if b=='DROP' else 'accuracy'
    nt='Table 2 p.7; text before table says traditional benchmarks were run on the pre-trained base GPT-4 model'
    if b=='GSM-8K': nt+='; part of GSM-8K train set was in GPT-4 pre-training mix (Appendix E)'
    if b=='DROP': nt+='; F1 score (0-100 in source)'
    add('GPT-4',b,P(g4),s if b!='GSM-8K' else '5-shot chain-of-thought',U,D,nt,met)
    add('GPT-3.5',b,P(g35),s if b!='GSM-8K' else '5-shot',U,D,'Table 2 p.7'+('; F1 score' if b=='DROP' else ''),met)
comp=[('U-PaLM','MMLU',70.7,'5-shot','Table 2 "LM SOTA" column'),('Flan-PaLM','MMLU',75.2,'5-shot','Table 2 "SOTA" column'),
      ('LLaMA','HellaSwag',84.2,'few-shot (shots not stated)','Table 2 "LM SOTA"; LLaMA (validation set)'),
      ('PaLM','AI2 Reasoning Challenge (ARC)',85.2,'8-shot','Table 2 "LM SOTA"'),('PaLM','WinoGrande',85.1,'5-shot','Table 2 "LM SOTA" (also listed as SOTA)'),
      ('PaLM','HumanEval',26.2,'0-shot','Table 2 "LM SOTA"'),('PaLM','DROP',70.8,'1-shot','Table 2 "LM SOTA"; F1'),
      ('Minerva','GSM-8K',58.8,'8-shot','Table 2 "LM SOTA"')]
for m,b,v,s,nt in comp:
    add(m,b,P(v),s,U,D,nt,'f1' if b=='DROP' else 'accuracy',org='Google')
# Table 1 exams (subset with unambiguous numeric scores)
t1=[('Medical Knowledge Self-Assessment Program',75,75,53,'%'),('Introductory Sommelier (theory knowledge)',92,92,80,'%'),
    ('Certified Sommelier (theory knowledge)',86,86,58,'%'),('Advanced Sommelier (theory knowledge)',77,77,46,'%')]
for b,a,nv,c,_ in t1:
    for m,v in (('GPT-4',a),('GPT-4 (no vision)',nv),('GPT-3.5',c)):
        add(m,b,P(v),'simulated exam conditions',U,D,'Table 1 p.5')
raw=[('Uniform Bar Exam (MBE+MEE+MPT)',(298,298,213),'points out of 400',400),('LSAT',(163,161,149),'scaled score',''),
     ('SAT Evidence-Based Reading & Writing',(710,710,670),'points out of 800',800),('SAT Math',(700,690,590),'points out of 800',800),
     ('GRE Quantitative',(163,157,147),'points out of 170',170),('GRE Verbal',(169,165,154),'points out of 170',170),
     ('USABO Semifinal Exam 2020',(87,87,43),'points out of 150',150),('USNCO Local Section Exam 2022',(36,38,24),'points out of 60',60),
     ('AMC 10',(30,36,36),'points out of 150',150),('AMC 12',(60,48,30),'points out of 150',150),
     ('Leetcode (easy)',(31,31,12),'problems solved out of 41',41),('Leetcode (medium)',(21,21,8),'problems solved out of 80',80),
     ('Leetcode (hard)',(3,3,0),'problems solved out of 45',45)]
for b,vals,met,n in raw:
    for m,v in zip(('GPT-4','GPT-4 (no vision)','GPT-3.5'),vals):
        add(m,b,v,'simulated exam conditions',U,D,f'Table 1 p.5; {met}','exam_score','other',n=n)
for m,v in zip(('GPT-4','GPT-4 (no vision)','GPT-3.5'),(392,392,260)):
    add(m,'Codeforces Rating',v,'simulated contests',U,D,'Table 1 p.5 (below 5th percentile)','elo','elo')

# ---- GPT-3 paper (Language Models are Few-Shot Learners), GPT-3 175B rows
U='https://arxiv.org/pdf/2005.14165v4'; D='2020-05-28'
def g3(b, vals, met='accuracy', table='', notes='', scale='fraction'):
    for shot,v in zip(('zero-shot','one-shot','few-shot'),vals):
        if v is None: continue
        add('GPT-3 175B',b,P(v) if scale=='fraction' else v,shot,U,D,f'{table}; source row "GPT-3 {shot.title()}"'+(f'; {notes}' if notes else ''),met,scale)
g3('LAMBADA',(76.2,72.5,86.4),table='Table 3.2 p.12'); g3('LAMBADA',(3.00,3.35,1.92),'perplexity','Table 3.2 p.12','lower is better','other')
g3('StoryCloze',(83.2,84.7,87.7),table='Table 3.2 p.12'); g3('HellaSwag',(78.9,78.1,79.3),table='Table 3.2 p.12')
g3('NaturalQS',(14.6,23.0,29.9),table='Table 3.3 p.13',notes='closed-book'); g3('WebQS',(14.4,25.3,41.5),table='Table 3.3 p.13',notes='closed-book')
g3('TriviaQA',(64.3,68.0,71.2),table='Table 3.3 p.13',notes='closed-book; few-shot on wiki split test server')
g3('Winograd (WSC273)',(88.3,89.7,88.6),table='Table 3.5 p.16',notes='asterisk: potential contamination')
g3('Winogrande (XL)',(70.2,73.2,77.7),table='Table 3.5 p.16')
g3('PIQA',(80.5,80.5,82.8),table='Table 3.6 p.17',notes='asterisk: potential contamination; body text states 81.0% zero-shot but table shows 80.5')
g3('ARC (Easy)',(68.8,71.2,70.1),table='Table 3.6 p.17'); g3('ARC (Challenge)',(51.4,53.2,51.5),table='Table 3.6 p.17')
g3('OpenBookQA',(57.6,58.8,65.4),table='Table 3.6 p.17')
for b,vals in (('CoQA',(81.5,84.0,85.0)),('DROP',(23.6,34.3,36.5)),('QuAC',(41.5,43.3,44.3)),('SQuADv2',(59.5,65.4,69.8))):
    g3(b,vals,'f1','Table 3.7 p.18',notes='F1')
g3('RACE-h',(45.5,45.9,46.8),table='Table 3.7 p.18'); g3('RACE-m',(58.4,57.4,58.1),table='Table 3.7 p.18')
add('GPT-3 175B','Penn Treebank (PTB)',20.5,'zero-shot',U,D,'Table 3.1 p.11; perplexity, lower is better','perplexity','other')
sg=[('SuperGLUE','Average',71.8,'score'),('SuperGLUE','BoolQ',76.4,'accuracy'),('SuperGLUE','CB',75.6,'accuracy'),('SuperGLUE','CB (F1)',52.0,'f1'),
    ('SuperGLUE','COPA',92.0,'accuracy'),('SuperGLUE','RTE',69.0,'accuracy'),('SuperGLUE','WiC',49.4,'accuracy'),('SuperGLUE','WSC',80.1,'accuracy'),
    ('SuperGLUE','MultiRC',30.5,'accuracy'),('SuperGLUE','MultiRC (F1a)',75.4,'f1a'),('SuperGLUE','ReCoRD',90.2,'accuracy'),('SuperGLUE','ReCoRD (F1)',91.1,'f1')]
for b,sub,v,met in sg:
    add('GPT-3 175B',b,P(v),'few-shot (32 examples per task)',U,D,'Table 3.8 p.19; test set','accuracy' if met=='accuracy' else met,subset=sub)

# ---- gpt-oss model card (arXiv 2508.10925) Tables 2, 3, 9
U='https://arxiv.org/pdf/2508.10925v1'; D='2025-08-05'
txt=open(S+'2508.10925v1.txt').read()
i3=txt.index('Table 3: Evaluations across multiple benchmarks'); t3=txt[i3:txt.index('3 Safety testing and mitigation approach', i3)]
mode=None
for line in t3.splitlines():
    if line.startswith('Benchmark ('):
        mode = 'elo' if 'Elo' in line else 'pct'
        continue
    m=re.match(r'^(.+?) ((?:-?\d+(?:\.\d+)? ){5}-?\d+(?:\.\d+)?)$', line.strip())
    if not m or mode is None: continue
    name=m.group(1); vals=[float(x) for x in m.group(2).split()]
    base=name; sets=[]
    mm=re.match(r'^(.*) \((no tools|with tools)\)$', name)
    if mm: base, sets = mm.group(1), [mm.group(2)]
    for i,(mod,eff) in enumerate([(a,b) for a in ('gpt-oss-120b','gpt-oss-20b') for b in ('low','medium','high')]):
        setting='; '.join([f'reasoning effort {eff}']+sets)
        if mode=='elo': add(mod,base,vals[i],setting,U,D,'Table 3 p.11','elo','elo')
        else: add(mod,base,P(vals[i]),setting,U,D,'Table 3 p.11'+('; MMMLU average over 14 languages' if 'MMMLU' in base else ''),'score' if 'Health' in base else 'accuracy')
t2=txt[txt.index('Table 2: MMMLU evaluation'):txt.index('=== PAGE 11 ===')]
cols=[('gpt-oss-120b','low'),('gpt-oss-120b','medium'),('gpt-oss-120b','high'),('gpt-oss-20b','low'),('gpt-oss-20b','medium'),('gpt-oss-20b','high'),('OpenAI o3-mini','high'),('OpenAI o4-mini','high'),('OpenAI o3','high')]
for line in t2.splitlines():
    m=re.match(r'^([A-Z][a-z]+) ((?:\d+\.\d ){8}\d+\.\d)$', line.strip())
    if not m: continue
    if m.group(1)=='Average': continue
    for (mod,eff),v in zip(cols,[float(x) for x in m.group(2).split()]):
        add(mod,'MMMLU',P(v),f'reasoning effort {eff}',U,D,'Table 2 p.10',subset=m.group(1))
for mod,(sa,sh,pa,ph) in (('gpt-oss-120b',(0.168,0.782,0.298,0.491)),('gpt-oss-20b',(0.067,0.914,0.155,0.532)),('OpenAI o4-mini',(0.234,0.750,0.356,0.361))):
    add(mod,'SimpleQA',sa,'no browsing',U,D,'Table 9 p.17')
    add(mod,'SimpleQA',sh,'no browsing',U,D,'Table 9 p.17; lower is better','hallucination rate','other')
    add(mod,'PersonQA',pa,'no browsing',U,D,'Table 9 p.17')
    add(mod,'PersonQA',ph,'no browsing',U,D,'Table 9 p.17; lower is better','hallucination rate','other')

# ---- GPT-4o mini launch post (inline text)
U='https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/'; D='2024-07-18'
for b,vals in (('MMLU',(82.0,77.9,73.8)),('MGSM',(87.0,75.5,71.7)),('HumanEval',(87.2,71.5,75.9)),('MMMU',(59.4,56.1,50.2))):
    for m,v in zip(('GPT-4o mini','Gemini Flash','Claude Haiku'),vals):
        add(m,b,P(v),'',U,D,'inline text of launch post')

out=str(ROOT / 'pipeline/collect/vendor_manual/openai_manual.csv')
with open(out,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=COLUMNS); w.writeheader(); [w.writerow(r) for r in rows]
print(len(rows))
