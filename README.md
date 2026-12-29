# Movie recommendation engine on MovieLens 100K

**[Try the live demo](https://kushalankush-movie-recs.streamlit.app/)** (free hosting: if it is asleep, press the wake button and wait about a minute)

**Problem:** Does a personalized recommender beat simply showing the most popular movies?  
**What I built:** Seven recommendation methods compared on a time-based split, and a demo app that explains each pick.  
**Result:** 5.1% better than popularity overall, short of my 10% target, but 30% better for the 121 users who had a rating history.  
**Data:** Real: 100,000 public MovieLens ratings.

![Movie recommendation demo](docs/screenshot.png)

## Results

Ranking quality (NDCG@10) on ratings made after the training period.

| Users | Popularity | My recommender (ALS) | Change (95% interval) |
|---|---:|---:|---:|
| All 390 scored users | 0.262 | 0.276 | +5.1% (+1.4% to +9.2%) |
| 121 users with a rating history | 0.144 | 0.187 | +30.0% (+7.4% to +57.2%) |

- **The 10% target was missed overall.** 69% of these users were new, and a personalized model has nothing to learn from for them.
- Three other matrix and similarity methods came close to ALS, so the choice of algorithm mattered less than having user history.
- Using age and gender for new users helped more: ALS plus that fallback was 11.1% better than popularity. I found this after the first results, so it needs a fresh test.

## How it works

1. Split 100,000 ratings by time, so the models never see the future.
2. Tune every model on a validation period only.
3. Score new users and returning users separately.
4. Explain each pick in the demo by the past ratings that caused it.

## Run it

```bash
pip install -r requirements-app.txt -c constraints.txt
python data/fetch_data.py            # downloads MovieLens 100K and checks it
streamlit run app/streamlit_app.py   # demo
python -m pytest -q                  # tests, under a minute
python run.py                        # rebuild every result, about 4 to 25 minutes
```

## Limits

One small dataset from 1997 and 1998. I changed some settings after seeing the first test results, so treat the numbers as exploratory. The first run is kept in `results/first_run/`.

**More detail:** [full report](docs/FULL_REPORT.md) · [protocol](PROTOCOL.md) · [data source and terms](data/PROVENANCE.md)

The ratings belong to GroupLens and are not stored in this repository. Python, NumPy, SciPy, scikit-learn, Streamlit, GitHub Actions. Code under the [MIT licence](LICENSE). Kushal Swaraj Ankush
