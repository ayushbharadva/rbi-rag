# RBI Rulebook RAG

Ask a question about RBI (Reserve Bank of India) rules in plain English. Get a short answer with the exact paragraph it came from, or an honest "I could not find this".

**In progress.** The plan is in [PLAN.md](PLAN.md) and the design is in [docs/architecture.md](docs/architecture.md).

The interesting part: RBI publishes almost the same rule separately for banks, NBFCs, payments banks and others. A simple RAG finds the right paragraph in the wrong rule. This project measures that problem and fixes it step by step.

## Source and limits

The 19 pages in `data/raw/` are unmodified copies from the [Reserve Bank of India website](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx), saved on 27 December 2026. RBI is the source of all rule text and does not endorse this project. Rules change, so check the current version on RBI's site. This is not legal advice.
