condition: L1 (chat, no profiling)
model: claude-opus-5-5
run: run2
date_utc: 2026-11-25
temperature: default (not settable)
prompt: L1_prompt.txt (verbatim, wrapped with: 'Answer using only the text in this message. Do not use any tools, files, or web access. Reply with your answer only.')
tools_used: 0
---
**Data-cleaning rules for picking the top 10% of clients**

What the 20-row sample shows:
- 7 of the 20 rows (35%) have no `client_id`.
- Some `item_text` values have spaces at the end, and one has repeated inner spaces ("STRAWBERRY   PICNIC BAG").
- `item_code` mixes digits and letters (84971S, 72807C), so it must be read as text.
- Two clients come from outside the UK (12347 Iceland; all others United Kingdom).
- Dates run from 2010-01-22 to 2011-12-08, so the last month is only partly covered.

The sample has no cancellations, negative quantities, zero prices, service codes or duplicates. In a log of about one million rows from an online retailer these are common, so every rule below must first be checked on the full file. Rules 1–10 are listed in the order I would apply them.

**1. Fix column types and keys**
- **Problem:** `client_id` loads as a decimal number (15179.0), so it no longer matches other tables. `item_code` loses its letter suffix or leading zeros. `ts` stays as text.
- **How to detect:** Check each column's type after loading. Look for `client_id` values ending in ".0" and for `item_code` values that contain letters.
- **How to handle (fix):** Read `client_id`, `doc_id` and `item_code` as text. Remove spaces around codes and make them uppercase. Parse `ts` as a date-time with one time zone, and log any rows that fail to parse.

**2. Missing `client_id`**
- **Problem:** About a third of the rows can't be linked to any client.
- **How to detect:** Count rows where `client_id` is empty, by month and by region. Also check what share of total revenue these rows carry.
- **How to handle (delete from the client ranking, keep and flag in the raw data):** Don't try to fill in the missing IDs. Report the count and the revenue share. Also say in the results that the "top 10%" only covers identified clients.

**3. Cancellations and returns**
- **Problem:** A cancelled order still counts as a purchase unless it is removed, which overstates the client's spending.
- **How to detect:** Look for `doc_id` values starting with "C" and for rows with `qty < 0`. Match each one to an earlier purchase with the same `client_id` and `item_code`.
- **How to handle (keep and flag, then net out):** Don't just delete the negative rows. Subtract each return from the client's totals. If a return can't be matched to a purchase, or the purchase happened before the analysis window, flag it and don't count it. If a client's net total falls below 0, set it to 0. Don't count fully cancelled orders as visits when measuring how often a client buys.

**4. Rows that aren't products**
- **Problem:** Codes such as POST, DOT, M/Manual, BANK CHARGES, AMAZONFEE, ADJUST, C2, CRUK, S and test codes are fees or bookkeeping entries, not goods the client bought.
- **How to detect:** List all codes that don't follow the usual pattern (5 digits, optionally followed by letters). Also look for descriptions such as "postage", "manual", "adjust", "fee" or "test".
- **How to handle (delete from revenue, keep and flag):** Leave these rows out of client spending. Shipping charges can be kept as a separate feature. Write the list of excluded codes down so it can be reviewed.

**5. Prices of zero or below**
- **Problem:** Zero prices are usually free samples or stock corrections. Negative prices are bookkeeping entries such as "Adjust bad debt".
- **How to detect:** Count rows with `unit_price <= 0` and look at their descriptions and `client_id`.
- **How to handle:** Delete rows with a negative price. Keep zero-price rows flagged but give them no value (they can still count towards how often a client buys, if needed). Treat missing prices the same way.

**6. Duplicate rows**
- **Problem:** A line recorded twice doubles that client's spending.
- **How to detect:** First look for rows identical in every column. Then look for rows that match on `doc_id`, `item_code`, `qty`, `unit_price` and `ts` but differ in description.
- **How to handle:** Delete rows identical in every column, keeping the first, and report how many were removed. For near-duplicates, keep the rows and flag them, because one order can legitimately contain the same item twice.

**7. Unusually large quantities or totals**
- **Problem:** Bulk orders and errors (for example, qty 80,995 that is cancelled straight away) can push a client into the top 10% by themselves.
- **How to detect:** Look at quantity and line total (qty × price) at the 99th and 99.9th percentiles, and with a median-based spread measure for each item. Also check whether a huge order is followed by a matching cancellation.
- **How to handle (keep and flag):** If a matching cancellation exists, rule 3 already removes it. Keep genuine bulk buyers, who may be wholesalers and valid targets. Re-run the ranking with the extreme values capped at the 99th percentile to see whether the top 10% changes.

**8. Time window and partial months**
- **Problem:** December 2011 is only partly covered (data ends 8 Dec). Any rows dated in the future or outside the agreed window would distort how recent and how frequent purchases look.
- **How to detect:** Count rows per month and find the earliest and latest timestamps.
- **How to handle (fix):** Fix one analysis window and one reference date (for example, the last timestamp plus one day) for measuring how recently a client bought. Delete rows outside the window. Note that the last month is incomplete.

**9. Text and region cleanup**
- **Problem:** Extra spaces and different spellings mean one product appears under several descriptions. One client can appear under several countries. Values like "Unspecified" or "EIRE" need a standard name.
- **How to detect:** Count `item_code` values that have more than one description. Count `client_id` values that have more than one `region`.
- **How to handle (fix):** Trim and collapse spaces and make descriptions uppercase. Group by `item_code`, not by description. Give each client the region they appear under most often, flag clients with several regions, and map region names to a standard list.

**10. Internal or test clients and other one-off checks**
- **Problem:** Staff accounts, test accounts or a single order linked to several clients make the ranking unreliable.
- **How to detect:** Look for clients with an unusually large number of orders or items. Check whether any `doc_id` is linked to more than one `client_id`, or to both a missing and a present `client_id`.
- **How to handle (keep and flag):** Review these cases by hand before the campaign list goes out. Delete only accounts confirmed to be internal or test accounts.

**After cleaning**
- Compute each line's value as qty × unit_price. Add up per client the net spending, number of separate purchases and date of last purchase. Then rank clients and take the top 10%.
- For each rule, log how many rows and how much revenue it removed or flagged.
- Check how sensitive the result is. Re-run the ranking with different choices: postage in or out, cancellations netted or deleted, outliers capped or not. Compare the top-10% lists (for example, by their overlap). If the list changes a lot, the cleaning choices need to be stated with the result.