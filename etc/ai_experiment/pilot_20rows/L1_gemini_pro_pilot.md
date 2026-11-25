condition: L1 (예비, 이전 프롬프트 'roughly 400,000 rows' 판으로 보임)
model: Gemini Pro (준형 님 확인, 세부 버전 미확인)
date: 2026-11-25 (준형 님이 전달)
settings: Gemini Pro 첫 사용(이전 대화 기록 없음). 프롬프트와 함께 프로포절 파일을 입력함 (준형 님 확인)
contamination: 프로포절이 함께 들어가 오염됨. 응답의 비상품 코드(POST, DOT, M, D, BANK CHARGES, AMAZONFEE), 0원 이하 가격, 대량 수량, 취소 매칭은 프로포절에 적힌 내용. 80,000개 주문·'wet, rusty' 재고 메모는 프로포절에 없지만, 데이터셋 이름이 프로포절에 있어 모델 기억의 근거로도 쓰지 않음. 예비 기록으로만 보관.
note: 준형 님이 대화창에 붙여 넣은 응답을 그대로 옮김. '글머리기호'는 붙여 넣을 때 생긴 글머리표 표시.
---
1. Identifier, Timestamp, and Region Standardization
글머리기호 Problem: client_id stored as floats (e.g., 12345.0 vs. 12345), inconsistent country labels (e.g., "UK" vs. "United Kingdom"), or timestamps outside the target one-year window split a single customer's spend across multiple records or distort the observation period.
글머리기호 Detection: Check for decimal suffixes or whitespace in client_id; inspect MIN(ts), MAX(ts), and unparseable date strings; run a distinct value audit on region.
글머리기호 Handling: Fix by casting client_id to a trimmed string/integer, standardizing ts to UTC, and mapping region values to ISO country codes. Delete rows with unparseable timestamps or dates outside the one-year analysis window.
2. Missing or Anonymous Client Identifiers
글머리기호 Problem: Guest checkouts or unauthenticated orders lack a valid client_id. Grouping nulls together creates a massive synthetic "customer" that distorts percentile thresholds, and these rows cannot be targeted in a CRM campaign anyway.
글머리기호 Detection: Filter for client_id IS NULL, empty strings, or placeholder values (e.g., '0', 'NaN', 'GUEST', 'UNKNOWN').
글머리기호 Handling: Delete from the CRM segmentation dataset (retain only in a separate staging table if reconciling total store revenue).
3. Exact Duplicate Line Items
글머리기호 Problem: Network retries or log-ingestion glitches can record the exact same invoice line twice, artificially doubling a customer's spend and pushing them into the top 10%.
글머리기호 Detection: Group across all eight columns (doc_id, item_code, item_text, qty, ts, unit_price, client_id, region) and flag groups with COUNT(*) > 1 where timestamps match to the second.
글머리기호 Handling: Delete exact duplicates, retaining one canonical row per group.
4. Internal Inventory Notes and Damaged-Stock Entries
글머리기호 Problem: Warehouse staff often log damaged, lost, or missing inventory directly in the transaction log using free-text notes in item_text, which do not represent customer purchasing behavior.
글머리기호 Detection: Scan item_text for lowercase operational notes or keywords (damaged, lost, wet, rusty, missing, check, ?), typically accompanied by unit_price = 0 or missing client_id.
글머리기호 Handling: Delete confirmed inventory write-off rows. For valid purchases where item_text merely has inconsistent casing or trailing spaces for the same item_code, fix by mapping each item_code to its most frequent clean item_text.
5. Non-Product Line Items (Shipping, Fees, Discounts, and Manual Adjustments)
글머리기호 Problem: Invoices frequently include postage (POST, DOT), bank/platform fees (BANK CHARGES, AMAZONFEE), manual adjustments (M), or promotional discounts (D). Counting shipping inflates spend for distant international buyers, while counting bank fees distorts true customer value.
글머리기호 Detection: Regex-match non-standard item_code formats (e.g., purely alphabetic or short administrative codes vs. standard numeric/alphanumeric SKUs) and search item_text for POSTAGE, CARRIAGE, DISCOUNT, FEE, MANUAL, or ADJUST.
글머리기호 Handling: Delete internal accounting/platform fees (BANK CHARGES, AMAZONFEE). Keep and flag (item_type = 'discount' vs. item_type = 'shipping') so discounts are netted into customer spend while shipping charges are excluded from the ranking metric.
6. Zero and Negative Unit Prices
글머리기호 Problem: unit_price equal to 0 usually indicates free promotional samples or missing price data, whereas unit_price less than 0 reflects accounting write-offs or bad-debt adjustments rather than customer orders.
글머리기호 Detection: Filter for unit_price <= 0 or unit_price IS NULL.
글머리기호 Handling: Delete rows where unit_price is less than 0 or NULL. Keep and flag (is_zero_price = TRUE) rows where unit_price equals 0 so they contribute $0 to monetary spend without corrupting average item price calculations.
7. Returns, Cancellations, and Credit Notes
글머리기호 Problem: Returns and cancelled orders appear as negative quantities (often with a 'C' prefix on doc_id). Ignoring them rewards serial returners with top-10% status; conversely, orphaned returns from purchases made prior to the one-year window can push a valid customer's net spend below zero.
글머리기호 Detection: Identify rows where qty is less than 0 or doc_id carries a cancellation prefix (e.g., C%), and check whether a matching positive purchase (client_id + item_code) exists earlier in the log.
글머리기호 Handling: Keep and flag (is_return = TRUE) so returns are netted against gross spend (SUM(qty * unit_price)). If an unmatched prior-period return leaves a client with negative total spend, fix by flooring their net spend at 0 (or delete the orphaned return row).
8. Extreme Quantity/Price Outliers and Immediate Reversals
글머리기호 Problem: Fat-finger entry errors (e.g., qty = 80,000 immediately followed by a -80,000 cancellation) inflate gross order counts, while B2B bulk wholesalers can crowd out B2C consumers from the top 10% if both share the same log.
글머리기호 Detection: Flag line items exceeding the 99.9th percentile (or z-score greater than 5) for qty or unit_price relative to that item_code's median, and check for matching offsetting rows (+qty and -qty) for the same client_id and item_code.
글머리기호 Handling: Delete paired "fat-finger + immediate cancellation" pairs so they do not inflate order frequency. Keep and flag (is_bulk_buyer = TRUE) genuine high-volume buyers so marketing can decide whether to route them to a B2B track rather than a consumer CRM promo.
9. Test Accounts, POS Walk-Ins, and Multi-Region Clients
글머리기호 Problem: Internal QA accounts or shared retail POS IDs accumulate massive spend and waste CRM rewards, while legitimate customers who ordered from two countries need a single canonical region for localized campaign delivery.
글머리기호 Detection: Audit the top 1% of client_id values for abnormal ordering cadence (e.g., automated daily test orders) and query COUNT(DISTINCT region) > 1 grouped by client_id.
글머리기호 Handling: Delete confirmed internal test or shared POS accounts. Keep and flag (is_multi_region = TRUE) genuine cross-border clients and fix their profile attribute by assigning their most recent (or modal) region.
