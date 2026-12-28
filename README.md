# Vellum

A curator has room for one short label beside an object. Which draft fits the case, which phrases repeat, and where might a visitor lose the thread? Vellum compares plain-text drafts against a word budget. It reports measurements, leaving the editorial decision to the curator.

The sample labels describe invented objects. Use fictional material only. This is an AI-assisted educational project.

## Hosted edition

[Open Vellum](https://vellum59f2a4c6b1.azurewebsites.net) · [Collection](https://vellum59f2a4c6b1.azurewebsites.net/collection) · [Demonstration and captions](https://github.com/suryareddy312/comm034-vellum/releases/tag/v1.0)

The Azure deployment uses Python 3.12 on Functions Flex Consumption. A Flask request reserves a Cosmos DB item by the SHA-256 digest of the original bytes. The HTTP host stages unseen text in a private inbox, then sends only its key and claim token to an Azure Storage queue. The queue worker checks the claim version, measures the draft, commits a completed profile and removes the input. A lifecycle rule covers orphaned inputs. Cosmos DB uses the item id as partition key and a state index for publication scans. Receipts expire after fifteen minutes, pending records after five, and completed profiles persist.

The button and timer call the same publisher. A full scan finds new profiles, transfers only missing facts, and replaces a compressed Parquet edition with an ETag check. Reports query that edition with DuckDB. The default UTC schedule is midnight, 08:00 and 16:00. The dashboard changes with public test data. The demonstration uses an isolated local example before showing the separate live Azure run.

### Deploying from a fresh checkout

Use an isolated, signed-in Azure CLI, Python with pip, and Terraform 1.9 or newer. Select the intended subscription explicitly. It needs permission to create role assignments and registrations for Microsoft.Web, Microsoft.Storage, Microsoft.DocumentDB and Microsoft.ManagedIdentity. Check that the region supports serverless Cosmos DB and Flex. The resource group must be new. Charges may accrue.

From the infra directory set TF_VAR_subscription_id to the selected subscription ID. Supply TF_VAR_group and TF_VAR_region if needed. Keep local state, generated archives and plans private. A secure unsynced working directory is recommended.

```
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -out=review.tfplan
terraform apply review.tfplan
```

The data module creates the database, queue and private containers. The reader module creates the plan, host, managed identity and schedule. The root assigns storage roles and the Cosmos DB native data contributor role. Terraform runs release.py with an explicit file allowlist and Linux wheels. This is a single apply. Inspect /health, then test /analyse, /jobs, /publish and /edition. A two-minute trial setting is permitted for testing. Reapply the default clock afterwards. The Flex provider can insert a key-based host setting even when shared keys are disabled. The configuration sets that field blank, keeps identity-based settings and checks the effective value.

For a teardown preview use `terraform plan -destroy`. Use `terraform destroy` only for a disposable deployment you intend to remove. This deletes all data in the group. The live demonstration was kept running and only a teardown plan was tested.

### Limitations

The public endpoints are for a small synthetic demonstration. There is no authentication, per-user isolation or production rate limiter. Do not send private data. Upload names, derived vocabulary and analytics may persist, and the public report can reveal opening words. The comparison budget is an editorial aid. It is not a readability test. This Azure implementation does not provide the Google Cloud deployment or Google billing report specified by COMM034.

The Flex resource configuration adapts [Microsoft’s Terraform example](https://github.com/Azure-Samples/azure-functions-flex-consumption-samples/tree/46c638a8f1053f6863f478e736290ba0646504fa/IaC/terraformazurerm). See NOTICE for its licence.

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
