# Why are flights late at Manchester?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/flights/).

## The problem

Manchester has some of the worst delays in the UK. Is that because of the airlines that fly there, or the airport itself?

## Summary

**Manchester was the UK's least punctual airport in 2025: 65.1% of its flights were on time, down from 74.8% in 2019.** I compared 2025 with 2019 using the Civil Aviation Authority's monthly returns: 24 files and 87,997 rows.

## Three key findings

1. **Manchester was the least punctual UK airport in 2025**: 65.1% of flights were on time, down from 74.8% in 2019.
2. **All 9 airlines with 3,000 or more Manchester flights ran later there than elsewhere**, by 7.4 points on average. The mix of airlines isn't the reason.
3. **Only 40% of Jet2's summer flights at Manchester were on time**, against 77% at Liverpool, 38 km away.

## Recommendation to management

The mix of airlines isn't the reason. All 9 airlines with 3,000 or more Manchester flights ran later there than at their other UK airports. For Jet2, I'd put a standby aircraft and crew at Manchester from June to September, when only 40% of its flights were on time.

## Method

- `clean.py` turns published percentages back into flight counts, so on-time rates can be added up correctly.
- `analyse.py` compares airports, airlines, months and routes, and each airline with itself elsewhere.
- `geo.py` makes the map outline, and `fuel.py` adds jet fuel prices for context.

## How I checked it

- The counts in each delay band add back up to the number of flights operated.

## Limits

- The files say how late a flight was, but not why.
- Arrivals and departures are combined, so a delay that started abroad counts against the UK airport.

## Run it yourself

1. From the [CAA punctuality statistics](https://www.caa.co.uk/data-and-analysis/uk-aviation-market/flight-punctuality/), download the monthly "Full Analysis" CSVs for 2019 and 2025 and save them in `raw/` as `201901_full.csv` and so on.
2. Save the [OurAirports](https://ourairports.com/data/) file `airports.csv` in `raw/ourairports/`.
3. Run:

```
pip install -r requirements.txt
python clean.py raw agg
python analyse.py . results tableau
```

## Tools

Python (pandas), Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

Punctuality figures: UK Civil Aviation Authority. Airport positions: OurAirports. Map outline: Natural Earth. Fuel prices: US Energy Information Administration.
