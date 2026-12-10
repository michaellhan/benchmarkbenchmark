"""Draw the verification sample for vendor_openai / vendor_anthropic (2026-12-10 check).
25 rows per file, stratified by eval_date year (>=1 per year, rest proportional), distinct benchmarks within a
year, numpy seed 20261210. Run from the repo root: .venv/bin/python -I pipeline/collect/vendor_verify_sample.py
Note: row indices refer to the CSVs as they were before the verification fixes (row count unchanged)."""
import pandas as pd, numpy as np
rows=[]
for v in ['openai','anthropic']:
    df=pd.read_csv(f'data/normalized/vendor_{v}.csv',keep_default_na=False)
    df['_file']=v; df['_idx']=df.index
    df['_year']=df.eval_date.str[:4]
    rows.append(df)
df=pd.concat(rows)
rng=np.random.default_rng(20261210)
out=[]
for v,g in df.groupby('_file'):
    # stratify by year: allocate 25 per vendor proportional-ish with min 1 per year
    years=g._year.value_counts()
    alloc={y:1 for y in years.index}
    rem=25-len(alloc)
    props=years/years.sum()
    extra=(props*rem).round().astype(int)
    for y in years.index: alloc[y]+=extra[y]
    for y,n in alloc.items():
        gy=g[g._year==y]
        # prefer distinct benchmarks
        gy=gy.sample(frac=1,random_state=int(rng.integers(1e9)))
        gy=gy.drop_duplicates('benchmark_raw')
        out.append(gy.head(n))
s=pd.concat(out)
print(len(s))
s.to_csv('pipeline/collect/vendor_manual/verification_sample_2026-12-10.csv',index=False)
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',60)
print(s[['_file','_idx','_year','model_raw','benchmark_raw','subset','value','setting','source_url']].to_string())
