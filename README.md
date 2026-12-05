# E-commerce Sales Data Cleaning

A simple Pandas project that cleans 103 e-commerce records and exports 100 records with the original 11 columns.

## Run

Install Pandas and run `python data_cleaning.py`. The script reads `data/raw_data.csv` and writes `data/cleaned_data.csv`. It prints category means, missing-value counts, and data types, and checks data quality before exporting.

## Cleaning rules

- Normalize text and dates (month-first); invalid dates remain missing.
- Correct categories by product name and remove duplicate orders, choosing gross-total matches for total-only conflicts.
- Correct known numeric typos; assume negative quantities are sign errors.
- Exclude nonpositive prices and prices above five times the median of at least three other valid prices for the same product.
- Estimate missing prices only when quantity is positive, using the mean of valid prices in the corrected category. These are estimates, not verified actual prices.
- Keep unknown quantities missing. Calculate gross totals before possible discounts; do not treat them as net revenue.
- Retain all 11 original columns and no extra data columns.

## Results

100 rows, 11 columns, 8 estimated prices, 5 unknown quantities, 1 unknown price, 5 unknown totals and 1 invalid date. The exported CSV was verified byte-for-byte against the previous detailed implementation. This simplified script uses Pandas rounding; the results match for this particular dataset. The separate reports contain the audit and category means from that verified previous run; the simplified script does not regenerate those reports. Verify permission to publish the source dataset before uploading it to GitHub.
