condition: L1 (chat, no profiling)
model: claude-opus-5-5
run: run3
date_utc: 2026-11-25
temperature: default (not settable)
prompt: L1_prompt.txt (verbatim, wrapped with: 'Answer using only the text in this message. Do not use any tools, files, or web access. Reply with your answer only.')
tools_used: 0
---
**Data-cleaning rules for picking the top 10% of clients by past purchases**

**What the 20-row sample shows, and what it can't show**
- `client_id` is blank in 7 of 20 rows (35%).
- `item_text` has trailing spaces and runs of spaces ("STRAWBERRY   PICNIC BAG", "EASTER CRAFT 4 CHICKS ").
- Some item codes end in a letter (84971S, 72807C, 84997C). These look like ordinary product variants, not service codes.
- Dates run from 2010-01 to 2011-12-08, and one row is from Iceland.
- The sample has no returns, zero prices, service codes or duplicates. Twenty rows are too few to rule them out across about 1M rows, so each rule below needs a full-file check before its handling is final.
- The blank-ID rows also have somewhat higher unit prices (8.47, 12.75, 4.13 and so on). With n=20 that is only a hint.

**Step 0. Fix data types and set the scope**
- Problem: types are inferred wrongly. `doc_id` may hold letter prefixes such as "C" or "A", `client_id` may load as a float like 15179.0, and `ts` may load as text.
- Detect: check the type of each column, and look for doc_ids that aren't all digits.
- Handle (fix): read `doc_id`, `item_code` and `client_id` as text, and `ts` as a datetime. Then set three things up front: the analysis window, the snapshot date (the day after the last `ts`) and the ranking metric (for example net revenue or an RFM score). Assume one currency unless told otherwise.

**Rules**

1. **Missing client_id**
   - Problem: the row can't be linked to a client, so it can't be ranked or targeted.
   - Detect: `client_id` is null, blank or a placeholder. Report the share of rows and of revenue, overall and by month.
   - Handle (delete from the ranking only): keep these rows in a raw table for total-revenue context. State what share of revenue they are. If it is large, the ranking only covers identified buyers.

2. **Cancellations and returns**
   - Problem: negative lines inflate or deflate a client's spend.
   - Detect: `doc_id` starts with "C", or `qty < 0`.
   - Handle (keep and flag, then net): mark them `is_cancel`. For the money metric, subtract them from the client's spend so a big buyer who returned everything doesn't rank high. Don't count cancelled invoices as purchase occasions in frequency. Where possible, match each return to its original purchase (same client and item, return dated later). Returns whose original sale falls before the window can push spend below zero, so floor net spend at 0 and flag the client.

3. **Non-product and service lines**
   - Problem: postage, fees, manual adjustments and bank charges aren't purchases of goods.
   - Detect: codes or text such as POST, DOT, M ("Manual"), D ("Discount"), C2 ("Carriage"), BANK CHARGES, AMAZONFEE, S ("SAMPLES"), PADS, gift vouchers, TEST, and "Adjust bad debt" (doc_id starting "A"). A practical filter is codes that aren't the usual 5 digits plus an optional letter, followed by a manual review of what it catches.
   - Handle (keep and flag, exclude from the main metric): leave letter-suffixed product codes in. Treat discounts as a sensitivity check rather than silently dropping them.

4. **Zero or negative unit_price**
   - Problem: free samples, write-offs and data errors add quantity without revenue.
   - Detect: `unit_price <= 0`.
   - Handle: delete negative-price adjustment rows. Flag zero-price rows and leave them out of the money metric. Optionally count them for frequency, but state the choice.

5. **Zero quantity or damage/stock-adjustment lines**
   - Problem: warehouse notes ("damaged", "?", "lost", "wet") that aren't sales.
   - Detect: `qty = 0`, or a missing or odd `item_text` together with a missing `client_id` and price 0.
   - Handle (delete): these are usually already covered by rules 1 and 4.

6. **Exact duplicate rows**
   - Problem: export errors double-count spend.
   - Detect: rows identical on all 8 columns.
   - Handle (delete, keeping one copy): log how many were removed.
   - Check also for one row per invoice and item. Repeated lines for the same item in one invoice can be real, so only remove fully identical rows.

7. **Overlap from stitched source files**
   - Problem: this looks like the public Online Retail II data, which comes as two yearly sheets that both contain 1–9 Dec 2010. The sample has rows on 2010-12-06 and 2010-12-07, inside that window. If the file was made by joining the two sheets, those days may be doubled.
   - Detect: count rows per day around Dec 2010, and find `doc_id` values that appear in both source parts.
   - Handle (delete, keeping one copy): rule 6 catches most of this, but check it explicitly.

8. **Outliers in quantity and value**
   - Problem: huge wholesale orders, or an order entered by mistake and cancelled straight away (for example 80,995 units bought and returned), can dominate a top-10% ranking.
   - Detect: quantiles of `qty` and of line value (p99, p99.9, max), and very large orders cancelled by the same client soon after.
   - Handle (keep and flag): after netting in rule 2, a mistaken order and its cancellation cancel out. Keep genuine large buyers, since they are the target. For the ranking, cap line value at p99.9 (winsorize) as a sensitivity check and report how much the top-10% list changes.

9. **Text normalisation**
   - Problem: the same item appears under slightly different descriptions (extra spaces, case).
   - Detect: trim and collapse spaces, then count the distinct `item_text` values per `item_code`.
   - Handle (fix): use `item_code` as the item key and a cleaned, most-frequent description as the label. This doesn't change client spend, but it matters for category or product-mix features.

10. **Price inconsistency for the same item**
    - Problem: the same code at very different prices, from bulk tiers or data errors.
    - Detect: spread of `unit_price` per `item_code`, with a flag above about 10 times the median.
    - Handle (keep and flag): price tiers are real. Only fix clear entry errors after review.

11. **Region consistency per client**
    - Problem: one client with several countries, or values like "Unspecified", "EIRE" or "European Community".
    - Detect: number of distinct `region` values per `client_id`.
    - Handle (fix or flag): give each client their main country for campaign eligibility (shipping, consent rules), and flag clients with more than one country.

12. **Incomplete periods and the time window**
    - Problem: the last month is partial (data ends around 2011-12-09), and older history may not reflect current value.
    - Detect: count rows per month and look for a sharp drop or gap.
    - Handle (keep and flag): compute recency against the snapshot date. Consider limiting the ranking to the last 12 months, and don't read the partial month as a decline.

13. **Timestamp sanity**
    - Problem: missing timestamps or dates outside the expected range.
    - Detect: nulls, minimum and maximum, future dates.
    - Handle: delete rows whose dates can't be read, and flag anything outside the range.

14. **Business clients vs end consumers**
    - Problem: if the campaign is meant for retail consumers, wholesale accounts distort the top 10%.
    - Detect: median quantity per line, order value, and how many distinct items a client buys.
    - Handle (keep and flag): add a segment flag and let the business decide whether to rank segments separately.

**Order to run them**
1. Fix types (step 0).
2. Remove exact duplicates and the file overlap (rules 6 and 7).
3. Flag cancellations, non-product lines and price ≤ 0 (rules 2, 3 and 4).
4. Remove adjustment and damage lines (rules 4 and 5).
5. Split off rows with no `client_id` (rule 1).
6. Normalise text and region (rules 9 and 11).
7. Aggregate to one row per client: net spend, number of distinct non-cancelled invoices, recency.
8. Apply outlier handling (rule 8) as a sensitivity check.
9. Rank clients and take the top 10%.

Keep a log of how many rows and how much revenue each rule removes or flags, and rerun the top-10% list under the main alternative choices (net vs gross spend, with or without capping, full history vs last 12 months) to show how stable it is.