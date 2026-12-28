# Vellum

A curator has room for one short label beside an object. Which draft fits the case, which phrases repeat, and where might a visitor lose the thread? Vellum compares plain-text drafts against a word budget. It reports measurements, leaving the editorial decision to the curator.

The sample labels describe invented objects. Use fictional material only. This is an AI-assisted educational project.

## Running the demonstration

Use Python 3.12 or 3.13. Create and activate a virtual environment, then run these commands in the extracted repository.

```
python -m pip install -r requirements-local.txt
python -m unittest discover -s tests -v
python preview.py
```

Open http://127.0.0.1:5058 and select **Use the three sample labels**. Keep all three checkboxes ticked and select **Compare drafts**. The word counts should be 52, 30 and 23. Set a different budget to examine the effect on fit. Collection uses the same fixed 35-word reference for everyone.

### Reproducing the pipeline

Start a fresh preview with `python preview.py --interval 60`. A clean process begins with an empty memory store. Analyse the sample labels, open Collection and press **Publish edition**. Compare a fourth text plus a renamed copy. Refresh Collection after the next minute boundary of the preview interval. Expect one addition. This preview uses a real local interval timer starting at process launch. The default interval is eight hours. Closing the preview discards local drafts, receipts and Parquet data.

### API

* POST /analyse accepts multipart draft fields and at least one show value from terms, openings and lengths. Setting example to bowl selects the bundled files. HTTP 202 returns a ticket, HTTP 200 includes drafts.
* GET /jobs/{ticket} polls one comparison for up to fifteen minutes. The API returns only the requested analysis groups together with word and sentence counts.
* GET /collection and GET /edition read the published edition as a page and JSON.
* POST /publish requires the header X-Vellum set to edition. The manual route has an eight-second cooldown after a publication. The custom header only prevents accidental cross-origin form posts. It does not authenticate callers.
* GET /health describes the active adapter and revision.

### Tests and limitations

With a fresh preview running, use `python tests/trial.py --pairs 5` in another terminal for timing observations. This submits synthetic data, so start a fresh process for the small example. Browser tests use Node.js and Playwright with Chromium. Install Playwright separately and run `node tests/browser.cjs http://127.0.0.1:5058 build/screens publish` against a fresh preview.

The top 50 ranking filters the 127 words in Figure 1 of the COMM034 coursework brief. Openings include stop words. A stored top 30 list can undercount rare opening words across the entire collection. See labels.py for the abbreviation list and punctuation rules. No live billing data is implied by running a local test.
