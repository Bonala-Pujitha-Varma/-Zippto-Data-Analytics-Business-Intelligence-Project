# Data cleaning

Raw files are never edited. Output: data/processed/orders_clean.csv.xz (one row per order; refunds in refund_amount; cancelled orders kept and labelled).

| issue | how_identified | rows_affected | correction | rows_before | rows_after |
| --- | --- | --- | --- | --- | --- |
| UTC and IST timestamps mixed | Text ends in Z (all legacy_pos) | 102224 | Added 5h30m to UTC rows | 340249 | 340249 |
| Inconsistent city spellings | value_counts on city | 102359 | Mapped 13 spellings to 4 cities | 340249 | 340249 |
| Duplicate order rows | Same order_id; all business fields equal after time/city fix | 3702 | Kept one row per order_id | 340249 | 336547 |
| Test orders | is_test = True | 900 | Removed | 336547 | 335647 |
| Refunds stored as negative rows | status = REFUNDED, id ends -R | 10005 | Moved onto the original order as refund_amount (uses order time) | 335647 | 325642 |
| Missing delivered_minutes | Null check | 18921 | Kept: only cancelled and refund rows | 325642 | 325642 |
| Missing promo_code | Null check | 280899 | Kept: means no promo | 325642 | 325642 |
| Text data types | Schema check | 325642 | created_at parsed to date-time | 325642 | 325642 |