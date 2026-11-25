condition: L1 (chat, no profiling)
model: claude-opus-5-5
run: run1
date_utc: 2026-11-25
temperature: default (not settable)
prompt: L1_prompt.txt (verbatim, wrapped with: 'Answer using only the text in this message. Do not use any tools, files, or web access. Reply with your answer only.')
tools_used: 0
---
**Data-cleaning rules for picking the top 10% of clients by past purchases**

First, what the 20-row sample shows. 7 of 20 rows (35%) have no client_id. Descriptions have stray spaces: "SMALL HEART FLOWERS HOOK " ends in a space, and "STRAWBERRY   PICNIC BAG" has several spaces in a row. Some item codes end in a letter (84971S, 72807C, 84997C). One client is outside the UK (12347, Iceland). Dates run from 2010-01 to 2011-12-08.

The sample has no cancellations, negative quantities, zero prices or non-product codes. That does not mean the full file of about 1M rows is free of them. The layout looks like the public "Online Retail II" dataset, which is known to contain all of those problems. Every rule below should be checked against the full file and its count recorded.

**Step 0: Read the columns as the right types (fix)**
- Problem: if doc_id is read as a number, a letter prefix (such as "C" for a cancellation) is lost or the load fails. If client_id is read as a number, it becomes a float like "15179.0" and stops matching other tables.
- Detect: look at the inferred column types, and check that doc_id fits the pattern `^[A-Z]?\d+$`.
- Handle: read doc_id, item_code and client_id as text. Parse ts as a datetime, and qty and unit_price as numbers. Log any row that fails to parse.

**Rule 1: Missing client_id (exclude from ranking, keep and flag)**
- Problem: you cannot rank or contact an unknown client. The sample suggests about a third of rows are missing it.
- Detect: client_id is NULL or empty. Compute the share of rows and the share of revenue affected, overall and by month.
- Handle: leave these rows out of the client ranking, but don't delete them from the source. Record the revenue share they represent, because it limits how much of total revenue the top 10% can "cover." Do not fill in a client_id from doc_id or region.

**Rule 2: Cancellations and returns (keep and net them)**
- Problem: cancelled lines (doc_id starting with "C", negative qty) overstate a client's value if you ignore them. If you delete only the cancellations and keep the original orders, clients who returned a lot end up ranked too high.
- Detect: `doc_id LIKE 'C%'` or `qty < 0`. Also check for negative qty without a "C" prefix (stock adjustments).
- Handle: keep cancelled lines with their negative amount, so each client's spend is net of returns. Rows with negative qty, no "C" prefix and no client_id are stock adjustments; drop them. Flag clients with a high cancellation rate, and leave out clients whose net spend is 0 or less. If a cancellation's original order falls before the analysis window, either keep it with a flag or limit netting to the same window, and write down which you chose.

**Rule 3: Lines that are not products (exclude from spend, keep and flag)**
- Problem: postage, bank charges, manual adjustments, marketplace fees, samples and test codes are not purchases.
- Detect: item codes that don't fit the product pattern (`^\d{5}[A-Za-z]{0,2}$`). Known examples are POST, DOT, M, D, C2, BANK CHARGES, AMAZONFEE, S, PADS, B and TEST. List the distinct codes that fail the pattern and review them by hand.
- Handle: leave them out of product spend, but keep a flag. Decide explicitly whether postage counts as client spend; the default is to exclude it. Codes with a letter suffix, like 84971S, are real product variants and must be kept.

**Rule 4: Price of zero or less (delete, or keep and flag)**
- Problem: free samples, data errors and debt adjustments ("Adjust bad debt" with a negative price) distort spend.
- Detect: `unit_price <= 0`, broken down by item_code and description.
- Handle: drop negative-price adjustment rows from spend. Leave zero-price rows out of spend, but keep a count per client as a flag.

**Rule 5: Exact duplicate rows (delete, and log the count)**
- Problem: rows loaded twice inflate both purchase frequency and spend.
- Detect: identical values in all 8 columns.
- Handle: keep one copy of each exact duplicate. Lines that share doc_id and item_code but differ in qty or price may be real repeat scans; keep them.

**Rule 6: Extreme quantities and prices (keep and flag, cap only for sensitivity checks)**
- Problem: one very large order, or one that was entered and then cancelled, can put a client in the top 10% on its own.
- Detect: look at the qty and unit_price percentiles (p50, p99, p99.9 and the maximum), and the share of a client's spend that comes from one line. Look for a large order with a matching cancellation of the same size.
- Handle: when the cancellation offsets it, Rule 2 handles it. Otherwise keep the line and flag it. As a robustness check, rank once with spend capped at p99.9 and compare the two lists.

**Rule 7: Wholesale or very large clients (keep and flag)**
- Problem: the top 10% may be mostly wholesalers. Whether that is acceptable depends on what the campaign is for.
- Detect: high average qty per line or a very high number of invoices.
- Handle: keep them and add a segment flag. Let the campaign owner decide whether to exclude them or rank them separately.

**Rule 8: Region and campaign eligibility (keep and flag)**
- Problem: the campaign may only be able to reach certain countries. Values like "Unspecified" have no usable region. A client may also appear with more than one region.
- Detect: list the distinct regions, and count client_ids that have more than one region.
- Handle: give each client its most frequent region. Apply the eligibility filter after ranking, or rank within each region if the campaign is regional.

**Rule 9: Analysis window and partial periods (fix by setting a window)**
- Problem: if clients are observed for different lengths of time, or the last month is cut short, recency and frequency are biased. The sample's last date is 2011-12-08, so December 2011 looks incomplete.
- Detect: monthly row counts and revenue, plus the minimum and maximum ts. Also check for times outside business hours.
- Handle: set a fixed window and a reference date (for example, the day after the last transaction) for recency. Decide whether to include the partial month, and mark it as partial.

**Rule 10: Inconsistent descriptions (fix, analysis is not affected)**
- Problem: stray spaces, and one item_code with several descriptions, break any grouping by text.
- Detect: TRIM and space-collapse changes the value. One item_code has more than one description.
- Handle: trim and collapse spaces, use item_code as the key, and treat the description as a label only. This does not affect client ranking.

**Rule 11: Aggregation level and ties (fix by defining the metric)**
- Problem: counting rows instead of invoices inflates frequency. Ties at the cutoff make "top 10%" ambiguous.
- Detect: compare rows per client with distinct doc_ids per client.
- Handle: spend per line = qty × unit_price. Frequency = distinct non-cancelled doc_ids per client. Compute the ranking (net spend, or an RFM score) on clients that pass the rules above. Break ties at the cutoff by recency, then frequency.

**Order and output**
Run the rules in this order: 0 → 5 → 3 → 4 → 2 → 1 → 9 → 6, 7, 8 → 11. Keep a record of how many rows and how much revenue each rule removes or flags. Keep a client-level table with all the flags, so the top-10% list can be redrawn under different rule choices. A sensitivity check worth reporting is how many clients stay in the top 10% when you switch between netting and deleting cancellations, and between including and excluding postage.