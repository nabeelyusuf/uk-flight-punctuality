"""Step 1: read the 24 monthly CAA 'Full Analysis' CSVs (2019 and 2025), turn percentages into flight counts,
and write one tidy table: month x airport x destination x airline, with counts per delay band.
    python clean.py <raw folder> <out folder>"""
import sys, os, glob
import pandas as pd

raw, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
BANDS = {'flights_more_than_15_minutes_early_percent': 'early_15plus', 'flights_15_minutes_early_to_1_minute_early_percent': 'early_1_15',
         'flights_0_to_15_minutes_late_percent': 'late_0_15', 'flights_between_16_and_30_minutes_late_percent': 'late_16_30',
         'flights_between_31_and_60_minutes_late_percent': 'late_31_60', 'flights_between_61_and_120_minutes_late_percent': 'late_61_120',
         'flights_between_121_and_180_minutes_late_percent': 'late_121_180', 'flights_between_181_and_360_minutes_late_percent': 'late_181_360',
         'flights_more_than_360_minutes_late_percent': 'late_360plus'}
frames, log = [], []
for f in sorted(glob.glob(os.path.join(raw, '20[0-9][0-9][0-9][0-9]_full.csv'))):
    d = pd.read_csv(f, encoding='utf-8-sig')
    d.columns = [c.strip().lower() for c in d.columns]
    n0 = len(d)
    d = d[d.reporting_period.notna()].copy()
    d['planned'] = d.number_flights_matched + d.actual_flights_unmatched + d.number_flights_cancelled
    for src, dst in BANDS.items():
        d[dst] = (d[src] / 100 * d.planned).round().astype(int)
    d['matched'] = d.number_flights_matched.astype(int)
    d['cancelled'] = d.number_flights_cancelled.astype(int)
    d['unmatched'] = d.actual_flights_unmatched.astype(int)
    d['delay_min_total'] = d.average_delay_mins * d.matched
    d['period'] = d.reporting_period.astype(int)
    d = d.rename(columns={'reporting_airport': 'airport', 'origin_destination_country': 'country', 'origin_destination': 'destination',
                          'airline_name': 'airline', 'scheduled_charter': 'sched'})
    keep = ['period', 'airport', 'country', 'destination', 'airline', 'sched', 'matched', 'unmatched', 'cancelled', 'planned',
            *BANDS.values(), 'delay_min_total']
    # check: band counts should add back to matched (rounding aside)
    late_sum = d[list(BANDS.values())].sum(axis=1)
    log.append((os.path.basename(f), n0, len(d), int(d.matched.sum()), int(late_sum.sum()), int(d.cancelled.sum())))
    frames.append(d[keep])
t = pd.concat(frames, ignore_index=True)
for c in ['airport', 'country', 'destination', 'airline']:
    t[c] = t[c].astype(str).str.strip()
t['year'] = t.period // 100
t['month'] = t.period % 100
t.to_csv(os.path.join(out, 'tidy.csv'), index=False)
L = pd.DataFrame(log, columns=['file', 'rows_raw', 'rows_kept', 'matched', 'band_sum', 'cancelled'])
L.to_csv(os.path.join(out, 'clean_log.csv'), index=False)
print(L.to_string(index=False))
print('rows', len(t), 'airports by year', t.groupby('year').airport.nunique().to_dict())
