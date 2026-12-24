"""Step 4 (context only): monthly US Gulf Coast jet fuel spot price, Jan 2019 - Dec 2025, from the US EIA
(series EER_EPJK_PF4_RGC_DPG, public domain), set beside the UK on-time share from analyse.py.
    python fuel.py <EIA xls> <site data folder>"""
import sys, os, json
import pandas as pd

src, site = sys.argv[1], sys.argv[2]
d = pd.read_excel(src, sheet_name='Data 1', skiprows=2)
d.columns = ['date', 'price']
d['date'] = pd.to_datetime(d.date)
d = d[(d.date >= '2019-01-01') & (d.date < '2026-01-01')].copy()
assert len(d) == 84, len(d)
d['month'] = d.date.dt.strftime('%Y-%m')
d[['month', 'price']].to_csv(os.path.join(site, 'fuel.csv'), index=False)

d['year'] = d.date.dt.year
yr = d.groupby('year').price.mean()
mo = pd.read_csv(os.path.join(site, 'months.csv'))
m25 = d[d.year == 2025].set_index(d[d.year == 2025].date.dt.month).price
o25 = mo[mo.year == 2025].set_index('month').ontime
ap = pd.read_csv(os.path.join(site, 'airports.csv')).set_index('airport')
K = dict(
    avg_2019=yr[2019], avg_2025=yr[2025], avg_2022=yr[2022], change_2019_2025=yr[2025] / yr[2019] - 1,
    peak=dict(month=d.loc[d.price.idxmax(), 'month'], price=d.price.max()),
    low=dict(month=d.loc[d.price.idxmin(), 'month'], price=d.price.min()),
    min_2025=m25.min(), max_2025=m25.max(),
    corr_2025_monthly=float(m25.corr(o25)),     # 12 points only: reported as "no clear link", not as evidence
    mcr_ontime_2025=ap.loc['Manchester', 'ontime_2025'], lpl_ontime_2025=ap.loc['Liverpool', 'ontime_2025'],
    mcr_lpl_gap_pts=(ap.loc['Liverpool', 'ontime_2025'] - ap.loc['Manchester', 'ontime_2025']) * 100,
)
K = {k: (round(float(v), 4) if isinstance(v, float) else v) for k, v in K.items()}
json.dump(K, open(os.path.join(site, 'fuel.json'), 'w'), indent=1, default=float)
print(json.dumps(K, indent=1, default=float))
print(yr.round(3).to_string())
