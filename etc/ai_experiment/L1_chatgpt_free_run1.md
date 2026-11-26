> **본 실험 제외 (2026-11-26, 수정 기록 D15).** prereg-v1 전에 받았고 입력 조건을 확인할 수 없어, 18회를 모두 새로 실행하기로 함. 기록으로만 보존.

condition: L1 (chat)
model: ChatGPT 무료 버전 (정확한 모델명 확인 필요)
run: run1
date: 2026-11-25 (준형 님 전달)
prompt: L1_prompt.txt (새 판, 'roughly 500,000 rows'로 보임: 응답이 적용 순서와 기준값을 제시) - 확인 필요
input: 프롬프트만 넣었는지, 새 대화인지 확인 필요
temperature: 앱 기본값
dataset_recognition_question: 확인 필요
note: 준형 님이 대화창에 붙여 넣은 응답을 그대로 옮김 (줄바꿈만 붙여 넣은 상태 그대로)
---
Data Cleaning Rules Before Customer Segmentation

The objective is to clean the transaction data before selecting the top 10% of customers for a CRM campaign. The cleaning process should remove invalid records, correct data inconsistencies, and identify unusual transactions without deleting genuine customer purchases.

The following rules will be applied in order.

1. Data Type and Format Validation

Problem: Incorrect data types and inconsistent formats can cause errors in analysis.

Detection: Check the data types and formats of all columns.

Handling: Fix incorrect formats. Convert doc_id, item_code, and client_id to strings, qty and unit_price to numeric values, and ts to datetime. Trim unnecessary spaces from text fields.

2. Missing Value Treatment

Problem: Missing values can prevent accurate customer identification and revenue calculation.

Detection: Calculate the number and percentage of missing values in each column.

Handling:

Delete records with missing doc_id or qty if the values cannot be recovered.
Exclude records with missing client_id from customer-level analysis.
Exclude records with missing ts from time-based analysis.
Keep and flag records with missing item_text or region.
Do not replace missing prices with zero or the mean without justification.
3. Duplicate Record Removal

Problem: Duplicate transactions can inflate purchase frequency and revenue.

Detection: Identify exact duplicate rows and repeated combinations of doc_id, item_code, client_id, qty, and unit_price.

Handling: Delete exact duplicate rows. Investigate repeated invoice lines before deleting them, because identical products may legitimately appear more than once on an invoice.

4. Invalid Quantity Detection

Problem: Incorrect or unusual quantities can distort purchasing behavior.

Detection: Check for zero, negative, and extremely large quantities.

Handling:

Delete records with qty = 0 if they do not represent valid business transactions.
Investigate negative quantities as potential returns or credit transactions.
Flag unusually large positive quantities.

For outlier detection, calculate the 99.9th percentile of positive quantities for each item_code, provided that the item has at least 100 observations. Otherwise, use the overall 99.9th percentile. Do not automatically delete outliers.

5. Invalid Unit Price Detection

Problem: Incorrect prices can distort customer spending and revenue calculations.

Detection: Check for zero, negative, and unusually high or low unit prices.

Handling:

Investigate negative prices as possible credit transactions.
Investigate zero prices as possible free samples or data-entry errors.
Flag unusually high or low positive prices.

Use the IQR method for each item_code. Flag prices outside the range Q1 - 3 × IQR and Q3 + 3 × IQR. For items with fewer than 100 observations, use the overall price distribution.

Do not automatically delete unusual prices because they may represent genuine discounts or premium products.

6. Cancellation and Return Identification

Problem: Cancelled orders and returned products can incorrectly increase customer purchase frequency and monetary value.

Detection: Examine negative quantities, document numbers, item descriptions, and invoice patterns. Check the company's documentation for cancellation and credit-note conventions.

Handling: Exclude confirmed cancelled transactions from purchase metrics. Subtract confirmed returns from customer revenue. Keep unmatched returns separately and flag them for investigation.

7. Timestamp Validation

Problem: Incorrect dates and timestamps can distort recency and purchase frequency calculations.

Detection: Check invalid dates, future dates, unexpected date gaps, and transactions outside the intended observation period.

Handling: Correct known formatting or timezone errors. Exclude records with invalid timestamps from time-based analysis. Define the observation period using the actual valid transaction dates and record the extraction date separately.

8. Invoice Consistency Check

Problem: One invoice associated with multiple customer IDs may lead to incorrect customer attribution.

Detection: Check whether each doc_id is associated with more than one client_id or inconsistent invoice timestamps.

Handling: Investigate conflicting records and correct them using reliable source information. If the correct customer cannot be identified, flag and exclude the ambiguous invoice from customer-level analysis.

9. Customer ID Standardization

Problem: Inconsistent customer IDs may cause one customer to be counted as multiple customers.

Detection: Check for leading or trailing spaces, inconsistent formats, and suspicious ID variations.

Handling: Standardize formatting and remove unnecessary spaces. Merge different IDs only when a reliable mapping confirms that they belong to the same customer.

10. Region Standardization

Problem: Different spellings and abbreviations of country names can create inconsistent geographical categories.

Detection: Examine unique values in the region column and identify spelling variations and abbreviations.

Handling: Standardize country names using the ISO 3166-1 country code reference. Keep unknown values as missing and flag them rather than guessing.

11. Item Code and Description Consistency

Problem: Inconsistent item descriptions can complicate product-level analysis and outlier detection.

Detection: Identify item codes associated with multiple descriptions and descriptions associated with multiple item codes.

Handling: Standardize text formatting and investigate inconsistent mappings. Do not merge different item codes unless the source confirms that they represent the same product.

12. Revenue Calculation and Validation

Problem: Incorrect revenue calculations can lead to inaccurate customer rankings.

Detection: Compare calculated revenue with available invoice-level or financial reports.

Handling: Calculate line-level revenue as:

Line Revenue = qty × unit_price

Calculate customer net revenue as:

Net Revenue = Gross Purchase Revenue - Return Value

Maintain separate measures for gross revenue, returns, and net revenue. If discounts, taxes, or shipping costs are not included in the dataset, document this limitation.

13. Final Customer Eligibility Check

Problem: Customers without valid purchase activity may be incorrectly included in the CRM ranking.

Detection: Aggregate the cleaned data by client_id and check purchase history, valid timestamps, and net revenue.

Handling: Exclude customers without valid purchases or reliable customer IDs. Retain customers with only one genuine purchase because they may still represent valuable potential customers.

Final Step: Customer Segmentation

After cleaning, calculate RFM metrics for each customer:

Recency: Number of days since the customer's last valid purchase.
Frequency: Number of distinct valid invoices purchased.
Monetary: Total net purchase revenue.

Rank customers using an RFM-based scoring method and select the top 10% for the CRM campaign.

Conclusion

The most important considerations are avoiding duplicate transactions, correctly handling returns and cancellations, and preventing genuine high-value purchases from being removed as outliers.

All cleaning decisions should be documented, and the original dataset should be retained to ensure that the analysis is reproducible and auditable.
