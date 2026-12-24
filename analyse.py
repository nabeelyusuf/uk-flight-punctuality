"""Step 2: from agg/tidy.csv build every number and table the page, Tableau and Power BI use.
    python analyse.py <project folder> <site data folder> <tableau data folder>
On time = from early up to 15 minutes late (CAA's definition), as a share of flights that operated.
Average delay = CAA's average delay in minutes per operated flight (early flights count as zero), weighted by flights."""
import sys, os, json, re
import pandas as pd

proj, site, tab = sys.argv[1:4]
for d in (site, tab):
    os.makedirs(d, exist_ok=True)
t = pd.read_csv(os.path.join(proj, 'agg', 'tidy.csv'))
SUMMER = 'Summer (Jun-Sep)'

# ---- brands: the CAA lists operating companies; group the ones that fly under one brand
BRAND = {'EASYJET UK LTD': 'easyJet', 'EASYJET EUROPE': 'easyJet', 'EASYJET SWITZERLAND': 'easyJet', 'EASYJET AIRLINE COMPANY LTD': 'easyJet',
         'RYANAIR': 'Ryanair', 'RYANAIR UK LTD': 'Ryanair', 'RYANAIR SUN': 'Ryanair',
         'BRITISH AIRWAYS PLC': 'British Airways', 'BA CITYFLYER LTD': 'British Airways', 'BA EUROFLYER LTD DBA BRITISH AIRWAYS': 'British Airways',
         'WIZZ AIR': 'Wizz Air', 'WIZZ AIR UK LTD': 'Wizz Air', 'WIZZ AIR MALTA': 'Wizz Air', 'KLM': 'KLM', 'KLM CITYHOPPER': 'KLM',
         'JET2.COM LTD': 'Jet2', 'TUI AIRWAYS LTD': 'TUI', 'LOGANAIR LTD': 'Loganair', 'AER LINGUS': 'Aer Lingus', 'AER LINGUS (UK) LTD': 'Aer Lingus',
         'EMERALD AIRLINES UK LTD': 'Emerald Airlines', 'EMERALD AIRLINES (IRELAND) LIMITED': 'Emerald Airlines',
         'VIRGIN ATLANTIC AIRWAYS LTD': 'Virgin Atlantic', 'VIRGIN ATLANTIC INTERNATIONAL': 'Virgin Atlantic',
         'SAS': 'SAS', 'SCANDINAVIAN AIRLINES IRELAND LTD': 'SAS', 'NORWEGIAN AIR INTERNATIONAL': 'Norwegian', 'NORWEGIAN AIR SHUTTLE': 'Norwegian',
         'NORWEGIAN AIR SHUTTLE AOC AS': 'Norwegian', 'NORWEGIAN AIR SWEDEN AB': 'Norwegian', 'NORWEGIAN AIR UK LTD': 'Norwegian',
         'THY TURKISH AIRLINES': 'Turkish Airlines', 'SWISS AIRLINES': 'Swiss', 'EUROWINGS LUFTVERKEHRS': 'Eurowings', 'AIR PORTUGAL': 'TAP Air Portugal',
         'FLYBE LTD': 'Flybe', 'THOMAS COOK AIRLINES LTD': 'Thomas Cook', 'BLUE ISLANDS LIMITED': 'Blue Islands', 'AURIGNY AIR SERVICES': 'Aurigny',
         'DELTA AIRLINES': 'Delta', 'VUELING AIRLINES': 'Vueling', 'SUNEXPRESS': 'SunExpress', 'PEGASUS AIRLINES': 'Pegasus',
         'AMERICAN AIRLINES': 'American Airlines', 'UNITED AIRLINES': 'United Airlines', 'QATAR AIRWAYS': 'Qatar Airways', 'EMIRATES': 'Emirates',
         'LUFTHANSA': 'Lufthansa', 'AIR FRANCE': 'Air France'}


def brand(a):
    if a in BRAND:
        return BRAND[a]
    n = a.split(' T/A ')[0].split(' DBA ')[-1]
    n = re.sub(r'\s*\(.*?\)', '', n.title()).replace(' Ltd', '').replace(' Plc', '').replace(' Gmbh', '')
    n = re.sub(r'\s+', ' ', n).strip(' ,')
    return n if len(n) <= 26 else n[:26].rstrip(' ,-')


t['brand'] = t.airline.map(brand)
_n = t[~t.brand.isin(set(BRAND.values()))].groupby('brand').airline.nunique()
_n = _n[_n.index.str.len() >= 25]
assert (_n == 1).all(), _n[_n > 1]   # truncating long names never merges two airlines (dropping a bracketed country, e.g. TAG Aviation (Malta), may)
AIRPORT = {'TEESSIDE INTERNATIONAL AIRPORT': 'Teesside', 'DURHAM TEES VALLEY': 'Teesside', 'BELFAST CITY (GEORGE BEST)': 'Belfast City',
           'LIVERPOOL (JOHN LENNON)': 'Liverpool', 'EAST MIDLANDS INTERNATIONAL': 'East Midlands', 'CARDIFF WALES': 'Cardiff',
           'BELFAST INTERNATIONAL': 'Belfast International', 'DONCASTER SHEFFIELD': 'Doncaster Sheffield', 'ISLE OF MAN': 'Isle of Man',
           'LEEDS BRADFORD': 'Leeds Bradford', 'LONDON CITY': 'London City'}
t['airport'] = t.airport.map(lambda a: AIRPORT.get(a, a.title()))
ICAO = {'Aberdeen': 'EGPD', 'Belfast City': 'EGAC', 'Belfast International': 'EGAA', 'Birmingham': 'EGBB', 'Bournemouth': 'EGHH', 'Bristol': 'EGGD',
        'Cardiff': 'EGFF', 'Doncaster Sheffield': 'GB-1212', 'Teesside': 'EGNV', 'East Midlands': 'EGNX', 'Edinburgh': 'EGPH', 'Exeter': 'EGTE',
        'Gatwick': 'EGKK', 'Glasgow': 'EGPF', 'Heathrow': 'EGLL', 'Isle of Man': 'EGNS', 'Jersey': 'EGJJ', 'Leeds Bradford': 'EGNM',
        'Liverpool': 'EGGP', 'London City': 'EGLC', 'Luton': 'EGGW', 'Manchester': 'EGCC', 'Newcastle': 'EGNT', 'Southampton': 'EGHI',
        'Southend': 'EGMC', 'Stansted': 'EGSS'}
assert set(t.airport) <= set(ICAO), set(t.airport) - set(ICAO)
oa = pd.read_csv(os.path.join(proj, 'raw', 'ourairports', 'airports.csv'), usecols=['ident', 'latitude_deg', 'longitude_deg']).set_index('ident')
t['dest'] = t.destination.str.title()
t['country'] = t.country.str.title()
t['ontime'] = t.early_15plus + t.early_1_15 + t.late_0_15
t['late60'] = t.late_61_120 + t.late_121_180 + t.late_181_360 + t.late_360plus
t['season'] = t.month.map(lambda m: SUMMER if 6 <= m <= 9 else 'Rest of year')
SUM = ['matched', 'ontime', 'delay_min_total', 'cancelled', 'planned', 'late60']


def agg(keys, d=t):
    a = d.groupby(keys)[SUM].sum()
    return a.assign(flights=a.matched, ontime_r=a.ontime / a.matched, avg_delay=a.delay_min_total / a.matched,
                    cancel=a.cancelled / a.planned, late60_r=a.late60 / a.matched)


def rate(d):
    return d.ontime.sum() / d.matched.sum()


K = {}
nat = agg(['year'])
for y in (2019, 2025):
    K[f'nat_{y}'] = dict(flights=int(nat.loc[y, 'flights']), ontime=nat.loc[y, 'ontime_r'], delay=nat.loc[y, 'avg_delay'],
                         cancel=nat.loc[y, 'cancel'], late60=nat.loc[y, 'late60_r'])
sea = agg(['year', 'season'])
K['season'] = {f'{y}|{s}': dict(ontime=sea.loc[(y, s), 'ontime_r'], delay=sea.loc[(y, s), 'avg_delay'], flights=int(sea.loc[(y, s), 'flights']))
               for y, s in sea.index}

# ---- months
mo = agg(['year', 'month']).reset_index()
mo['ontime'] = mo.ontime_r
mo[['year', 'month', 'flights', 'ontime', 'avg_delay', 'cancel']].round(4).to_csv(os.path.join(site, 'months.csv'), index=False)
m25 = mo[mo.year == 2025].set_index('month')
m19 = mo[mo.year == 2019].set_index('month')
K['best_month_2025'] = dict(month=int(m25.ontime.idxmax()), ontime=m25.ontime.max())
K['worst_month_2025'] = dict(month=int(m25.ontime.idxmin()), ontime=m25.ontime.min())
K['months_better_than_2019'] = [int(m) for m in m25.index if m25.ontime[m] > m19.ontime[m]]

# ---- airports (2025 + 2019)
ap = agg(['airport', 'year']).reset_index()
w = ap.pivot(index='airport', columns='year', values=['flights', 'ontime_r', 'avg_delay', 'cancel', 'late60_r'])
w.columns = [f'{a.replace("_r", "")}_{y}' for a, y in w.columns]
w = w.reset_index()
w['icao'] = w.airport.map(ICAO)
w['lat'] = w.icao.map(oa.latitude_deg).round(4)
w['lon'] = w.icao.map(oa.longitude_deg).round(4)
assert w.lat.notna().all()
w['change_pts'] = (w.ontime_2025 - w.ontime_2019) * 100
ap_s = agg(['airport', 'year', 'season']).reset_index()
ss = ap_s[ap_s.year == 2025].pivot(index='airport', columns='season', values='ontime_r')
w['summer_ontime_2025'] = w.airport.map(ss[SUMMER])
w['rest_ontime_2025'] = w.airport.map(ss['Rest of year'])
w = w.sort_values('flights_2025', ascending=False)
w.round(4).to_csv(os.path.join(site, 'airports.csv'), index=False)
big = w[w.flights_2025 >= 20000].sort_values('ontime_2025')
K['airports_big_n'] = len(big)
K['worst_big_airport'] = big.iloc[0][['airport', 'flights_2025', 'ontime_2025', 'ontime_2019', 'avg_delay_2025', 'avg_delay_2019', 'change_pts',
                                      'summer_ontime_2025', 'late60_2025', 'late60_2019']].to_dict()
K['second_worst_big_airport'] = big.iloc[1][['airport', 'ontime_2025']].to_dict()
K['best_big_airport'] = big.iloc[-1][['airport', 'flights_2025', 'ontime_2025', 'avg_delay_2025']].to_dict()
both = w.dropna(subset=['flights_2019', 'flights_2025'])
K['airports_worse_than_2019'] = int((both.change_pts < 0).sum())
K['airports_both'] = len(both)
K['biggest_airport_fall'] = both.sort_values('change_pts').iloc[0][['airport', 'change_pts']].to_dict()
import math
_m, _l = w.set_index('airport').loc['Manchester'], w.set_index('airport').loc['Liverpool']
_p1, _p2, _dl = math.radians(_m.lat), math.radians(_l.lat), math.radians(_l.lon - _m.lon)
K['mcr_lpl_km'] = 6371 * math.acos(math.sin(_p1) * math.sin(_p2) + math.cos(_p1) * math.cos(_p2) * math.cos(_dl))
K['liverpool'] = w.set_index('airport').loc['Liverpool', ['ontime_2025', 'avg_delay_2025', 'flights_2025', 'summer_ontime_2025']].to_dict()

# ---- airlines (brands with 8,000+ flights in 2025)
al = agg(['brand', 'year']).reset_index()
a = al.pivot(index='brand', columns='year', values=['flights', 'ontime_r', 'avg_delay', 'cancel', 'late60_r'])
a.columns = [f'{c.replace("_r", "")}_{y}' for c, y in a.columns]
a = a[a.flights_2025 >= 8000].reset_index().sort_values('ontime_2025')
a['change_pts'] = (a.ontime_2025 - a.ontime_2019) * 100
a.round(4).to_csv(os.path.join(site, 'airlines.csv'), index=False)
K['airlines_n'] = len(a)
ai = a.set_index('brand')
K['jet2'] = ai.loc['Jet2'].to_dict()
K['tui'] = ai.loc['TUI'].to_dict()
K['best_airline'] = a.iloc[-1][['brand', 'ontime_2025', 'flights_2025']].to_dict()
K['biggest_fall'] = a.dropna(subset=['change_pts']).sort_values('change_pts').iloc[0][['brand', 'ontime_2019', 'ontime_2025', 'change_pts', 'flights_2019', 'flights_2025']].to_dict()

# ---- same airline, different airport: each brand's on-time at Manchester vs at every other reporting airport (2025)
t25 = t[t.year == 2025]
pen = []
for b, g in t25.groupby('brand'):
    at, el = g[g.airport == 'Manchester'], g[g.airport != 'Manchester']
    if at.matched.sum() >= 3000 and el.matched.sum() >= 3000:
        pen.append(dict(brand=b, flights_mcr=int(at.matched.sum()), ontime_mcr=rate(at), flights_else=int(el.matched.sum()), ontime_else=rate(el)))
pen = pd.DataFrame(pen)
pen['gap_pts'] = (pen.ontime_mcr - pen.ontime_else) * 100
pen = pen.sort_values('gap_pts')
pen.round(4).to_csv(os.path.join(site, 'manchester_gap.csv'), index=False)
K['mcr_gap'] = dict(n=len(pen), n_worse=int((pen.gap_pts < 0).sum()), mean_gap=float(pen.gap_pts.mean()),
                    share_of_mcr=float(pen.flights_mcr.sum() / t25[t25.airport == 'Manchester'].matched.sum()))
# mix check: Manchester's 2025 on-time if each airline flew there at its own rate elsewhere
mx = t25[t25.airport == 'Manchester'].groupby('brand')[['matched', 'ontime']].sum()
el = t25[t25.airport != 'Manchester'].groupby('brand')[['matched', 'ontime']].sum()
ok = [b for b in mx.index if b in el.index and el.loc[b, 'matched'] >= 500]
cov = mx.loc[ok]
er = el.loc[ok, 'ontime'] / el.loc[ok, 'matched']
K['mcr_expected'] = dict(expected=float((cov.matched * er).sum() / cov.matched.sum()), actual=float(cov.ontime.sum() / cov.matched.sum()),
                         share_covered=float(cov.matched.sum() / mx.matched.sum()))
# Jet2 by airport
j = agg(['airport'], t25[t25.brand == 'Jet2']).reset_index()
j = j[j.flights >= 1500].sort_values('ontime_r')
j[['airport', 'flights', 'ontime_r', 'avg_delay']].rename(columns={'ontime_r': 'ontime'}).round(4).to_csv(os.path.join(site, 'jet2_airports.csv'), index=False)
jm = t25[(t25.brand == 'Jet2') & (t25.airport == 'Manchester')]
jms = jm[jm.month.between(6, 9)]
K['jet2_mcr'] = dict(flights=int(jm.matched.sum()), ontime=rate(jm), delay=jm.delay_min_total.sum() / jm.matched.sum(),
                     summer_ontime=rate(jms), summer_flights=int(jms.matched.sum()), summer_late=int(jms.matched.sum() - jms.ontime.sum()),
                     summer_late60=int(jms.late60.sum()), summer_days=122)
jl = t25[(t25.brand == 'Jet2') & (t25.airport == 'Liverpool')]
K['jet2_lpl'] = dict(flights=int(jl.matched.sum()), ontime=rate(jl), summer_ontime=rate(jl[jl.month.between(6, 9)]))
jo = t25[(t25.brand == 'Jet2') & (t25.airport != 'Manchester')]
K['jet2_else'] = dict(flights=int(jo.matched.sum()), ontime=rate(jo), summer_ontime=rate(jo[jo.month.between(6, 9)]))
# Jet2 at Manchester, month by month, 2019 and 2025
jmm = t[(t.brand == 'Jet2') & (t.airport == 'Manchester')].groupby(['year', 'month'])[['matched', 'ontime']].sum()
jmm['ontime_rate'] = jmm.ontime / jmm.matched
jmm.reset_index().rename(columns={'matched': 'flights', 'ontime': 'ontime_flights'}).round(4).to_csv(os.path.join(site, 'jet2_mcr_months.csv'), index=False)
# Manchester vs Liverpool vs UK by month 2025
cmp = []
for name, d in [('Manchester', t25[t25.airport == 'Manchester']), ('Liverpool', t25[t25.airport == 'Liverpool']), ('All UK airports', t25)]:
    g = d.groupby('month')[['matched', 'ontime']].sum()
    for m, row in g.iterrows():
        cmp.append(dict(series=name, month=m, flights=int(row.matched), ontime=row.ontime / row.matched))
pd.DataFrame(cmp).round(4).to_csv(os.path.join(site, 'mcr_lpl_months.csv'), index=False)
j19 = t[(t.year == 2019) & (t.brand == 'Jet2') & (t.airport == 'Manchester')]
K['jet2_mcr_2019'] = dict(flights=int(j19.matched.sum()), ontime=rate(j19))

# ---- routes (airport -> destination, 2025, 1,000+ flights)
r = agg(['airport', 'dest', 'country'], t25).reset_index()
r = r[r.flights >= 1000].sort_values('ontime_r')
r['ontime'], r['late60'] = r.ontime_r, r.late60_r
rs = agg(['airport', 'dest', 'season'], t25).reset_index()
rs = rs[rs.season == SUMMER].set_index(['airport', 'dest']).ontime_r
r['summer_ontime'] = [rs.get((x, y)) for x, y in zip(r.airport, r.dest)]
cols = ['airport', 'dest', 'country', 'flights', 'ontime', 'avg_delay', 'late60', 'summer_ontime']
r[cols].round(4).to_csv(os.path.join(site, 'routes_all.csv'), index=False)
K['routes_n'] = len(r)
K['worst_route'] = r.iloc[0][cols].to_dict()
K['best_route'] = r.iloc[-1][cols].to_dict()
K['worst15_mcr'] = int((r.head(15).airport == 'Manchester').sum())
K['worst15_countries'] = r.head(15).country.value_counts().to_dict()

# ---- traveller chooser: destination x UK airport x brand, 2025 (100+ flights)
c = agg(['dest', 'country', 'airport', 'brand'], t25).reset_index()
c = c[c.flights >= 100]
cs = agg(['dest', 'airport', 'brand', 'season'], t25).reset_index()
cs = cs[cs.season == SUMMER].set_index(['dest', 'airport', 'brand'])
c['summer_flights'] = [cs.flights.get(k) for k in zip(c.dest, c.airport, c.brand)]
c['summer_ontime'] = [cs.ontime_r.get(k) for k in zip(c.dest, c.airport, c.brand)]
c = c.drop(columns=['ontime']).rename(columns={'ontime_r': 'ontime'})
c = c[['dest', 'country', 'airport', 'brand', 'flights', 'ontime', 'avg_delay', 'summer_flights', 'summer_ontime']].round(4)
c = c.sort_values(['dest', 'ontime'], ascending=[True, False])
c.to_csv(os.path.join(site, 'chooser.csv'), index=False)
K['chooser_rows'] = len(c)
K['chooser_dests'] = int(c.dest.nunique())
K['palma'] = c[c.dest == 'Palma De Mallorca'].sort_values('ontime')[['airport', 'brand', 'flights', 'ontime']].to_dict('records')

# ---- cleaning log numbers
L = pd.read_csv(os.path.join(proj, 'agg', 'clean_log.csv'))
K['rows_raw'] = int(L.rows_raw.sum())
K['files'] = len(L)
K['airports_2019'] = int(t[t.year == 2019].airport.nunique())
K['airports_2025'] = int(t[t.year == 2025].airport.nunique())

# ---- fact table for Tableau and Power BI: year-month x airport x brand x destination
f = t.groupby(['year', 'month', 'airport', 'brand', 'dest', 'country'], as_index=False)[SUM].sum()
f['month_start'] = pd.to_datetime(dict(year=f.year, month=f.month, day=1)).dt.strftime('%Y-%m-%d')
f['season'] = f.month.map(lambda m: SUMMER if 6 <= m <= 9 else 'Rest of year')
f['delay_min_total'] = f.delay_min_total.round(0).astype(int)
for col in ['matched', 'ontime', 'cancelled', 'planned', 'late60', 'year', 'month']:
    f[col] = f[col].astype(int)
f = f.rename(columns={'matched': 'flights', 'ontime': 'ontime_flights', 'late60': 'late60_flights'})
f = f[['month_start', 'year', 'month', 'season', 'airport', 'brand', 'dest', 'country', 'flights', 'ontime_flights', 'late60_flights',
       'cancelled', 'planned', 'delay_min_total']]
f = f[f.planned > 0]
f.to_csv(os.path.join(tab, 'flights_fact.csv'), index=False)
w[['airport', 'icao', 'lat', 'lon']].to_csv(os.path.join(tab, 'airports_dim.csv'), index=False)
K['fact_rows'] = len(f)
assert f.flights.sum() == t.matched.sum() and f.ontime_flights.sum() == t.ontime.sum()


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    if hasattr(o, 'item'):
        o = o.item()
    if isinstance(o, float):
        return round(o, 5)
    return o


json.dump(clean(K), open(os.path.join(site, 'summary.json'), 'w'), indent=1)
print(json.dumps(clean(K), indent=1))
