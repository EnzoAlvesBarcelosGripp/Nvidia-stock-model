# NVIDIA sentiment and channels

*Data as of December 2026. This document lists where text about NVIDIA comes from, how it is used and the rules for collecting it.*

## Summary

* Approach
* Agentic classification
* Scope and rules
* News
* Government sources
* Financial sources
* Tech sources
* NVIDIA's own channels
* Not included for now
* Sources

## Approach

The model combines two uses of text.

| Use | Source | Role |
| --- | --- | --- |
| Event base | Official sources | Each relevant event is a new input to the model |
| Alarm | News | Finds unscheduled events and adds them to the calendar |

* **Event base:** at each date in 10-event-calendar, the model receives what the event revealed and makes a new forecast. Official sources give an exact time for each event.
* **News as alarm:** news is not scored for sentiment. It is used to find events that the calendar does not list, such as the Megaspeed reports, the SEC review and the pause in China shipments in 2026, which the press reported before any official source.
* **Date of an unscheduled event:** the day it first became public, even if the official confirmation came later.

## Agentic classification

An agentic system collects the texts and classifies each event.

* **Task:** extract facts from the text (event type, who acted, what changed, figures) rather than judge whether the news is good or bad.
* **No outside access:** the agent cannot search the web or read anything published after the event.
* **Training leakage:** a language model may already know what happened after an event from its training data. Restricting its tools does not remove this knowledge.
* **Controls:** hide company names, products, dates and figures where possible; test final results only on events after the model's training cutoff; compare results with and without hidden names to measure the leakage.
* **Check:** a chronologically consistent model, trained only on data available before each date, can serve as a comparison.
* **Reproducibility:** fix the model version and store every prompt and answer.

## Scope and rules

* **Full text only:** each source must give the full text of the article or statement. Headlines, snippets and summaries are not enough.
* **No ready-made sentiment:** scores from providers (bullish, bearish, tone) are not used. Any measure comes from the agentic classification.
* **Two dates per item:** the date and time of publication, and the date of collection. The model uses the publication time.
* **Version of the time:** for history, prefer archives that keep the page as it was published, since articles can be edited later.
* **Terms of use:** collect only where the site's terms allow it, and keep the texts out of the public repository.
* **Horizon:** the model works in short and medium term, so text is grouped by time window, not read minute by minute.

## News

| Source | What it gives | Access |
| --- | --- | --- |
| CC-News (Common Crawl) | Full text of news sites, 2016 to 2024 | Free, CC-BY-4.0 |
| NewsAPI.ai (Event Registry) | Full text, history since 2014 | Paid, free test plan |
| The Guardian | Full text, one publisher | Free for non-commercial use |
| Own scraping and RSS | Recent news and gaps | Free, limited by site terms |

* **CC-News first:** it is an archive of news pages collected at the time, with the extracted text and publication date. It covers most of the history.
* **Scraping for the rest:** from 2025 on, and for sites missing from CC-News.
* **Excluded:** APIs that return only snippets, such as NewsAPI.org, and APIs whose main output is a sentiment score, such as Alpha Vantage.
* **GDELT:** useful only to find article links and dates, since it gives tone scores but not the text.

## Government sources

| Country | Source | What to collect |
| --- | --- | --- |
| United States | Commerce and BIS | Export control announcements |
| United States | Federal Register | Published rules, with dates |
| United States | White House | Proclamations and statements, such as tariffs |
| United States | Congress.gov | Bills and hearings |
| United States | DOJ and SEC | Indictments and enforcement actions |
| China | MOFCOM | Press conferences and export control notices |
| China | Ministry of Foreign Affairs | Daily press briefings |
| China | SAMR, CAC, customs | Antitrust, purchase guidance, imports |
| Taiwan | Ministry of Economic Affairs | Export controls and chip policy |

* **Announcement before publication:** a Commerce release often comes days before the rule appears in the Federal Register. The release date is the one that counts.
* **China:** English versions are partial, and some sites are slow from outside China. State media (Xinhua, Global Times) records Beijing's position but is not a fact check.
* **Taiwan:** policy on TSMC, exports to China and the US-Taiwan trade deal.

## Financial sources

**Regulators and exchanges**

* **SEC EDGAR:** 8-K, 10-Q, 10-K and Form 4 filings, with the exact time each was accepted.
* **Taiwan's MOPS:** monthly revenue of TSMC, Foxconn, Quanta and Wistron, filed early each month.
* **Fed and BLS:** statements, minutes and CPI (see 10-event-calendar).

**News outlets**

* **Reuters, Bloomberg, WSJ, FT:** broke most of the NVIDIA stories of 2026, such as the Megaspeed reports, the SEC review and the pause in China shipments. Most are behind paywalls, which limits collection.
* **CNBC:** open, and often carries Reuters stories.

## Tech sources

* **Open:** Tom's Hardware, The Register, TechPowerUp, Ars Technica.
* **Taiwan supply chain:** DigiTimes (partly paid) and TrendForce (press releases open).
* **Paid analysis:** SemiAnalysis and The Information.

## NVIDIA's own channels

* **Newsroom and blog:** product launches, partnerships and event recaps. The tone is always positive, so the count of announcements may say more than the text.
* **Earnings materials:** press release, CFO commentary and the call. Transcripts are usually paid, but webcasts are on the investor site.
* **Keynotes:** CES, GTC and Computex (see 10-event-calendar).


## Sources

* [Common Crawl: news dataset](https://blog.commoncrawl.org/blog/news-dataset-available)
* [Hugging Face: Infini News corpus (CC-News)](https://huggingface.co/datasets/ruggsea/infini-news-corpus)
* [NewsAPI.ai: plans](https://newsapi.ai/plans)
* [Geekflare: news APIs in 2026](https://geekflare.com/guides/global-news-api/)
* [Parallel: free news APIs in 2026](https://parallel.ai/articles/best-free-news-api)
* [Postproxy: X API pricing in 2026](https://www.postproxy.dev/blog/x-api-pricing-2026/)
* [BigIdeasDB: Reddit API in 2026](https://bigideasdb.com/reddit-api-pricing)
* [Stocktwits: terms](https://stocktwits.com/terms)
* [LSE Business Review: StockTwits sentiment and returns](https://blogs.lse.ac.uk/businessreview/?p=22489)
* [Checkley et al. (2017): The Hasty Wisdom of the Mob](https://eprints.glos.ac.uk/4294/1/The%20Hasty%20Wisdom%20of%20the%20Mob.pdf)
* [Glasserman and Lin (2023): look-ahead bias in GPT sentiment analysis](https://arxiv.org/abs/2309.17322)
* [He et al. (2025): Chronologically Consistent Large Language Models](https://arxiv.org/abs/2502.21206v3)
* [He et al. (2025): Chronologically Consistent Generative AI](https://arxiv.org/abs/2510.11677v1)