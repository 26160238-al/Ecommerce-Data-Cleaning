import pandas as pd
from pathlib import Path

# Run from any folder. Input and output are next to this script.
base = Path(__file__).resolve().parent

# 1. Load and inspect the original data
raw = pd.read_csv(base / 'data/raw_data.csv', dtype='string')
raw.columns = raw.columns.str.strip().str.lower().str.replace(r'\s+', '_', regex=True)
df = raw.copy()
print('Before cleaning:', df.shape)
print(df.isna().sum())

# 2. Clean text values
text_columns = ['customer_name', 'order_id', 'product', 'category',
                'payment_method', 'status']
for column in text_columns:
    df[column] = df[column].str.strip().str.replace(r'\s+', ' ', regex=True)
df['product'] = df['product'].replace({'shoes': 'Shoes'})

# 3. Standardize dates (month first); invalid dates stay missing
original_dates = df['order_date'].str.strip()
dates = pd.to_datetime(original_dates, format='%m/%d/%Y', errors='coerce')
for fmt in ['%m-%d-%Y', '%b %d %Y', '%Y-%m-%d']:
    dates = dates.fillna(pd.to_datetime(original_dates, format=fmt, errors='coerce'))
df['order_date'] = dates

# 4. Correct categories using the product name
categories = {
    'Smartphone': 'Electronics', 'Laptop': 'Electronics',
    'Smartwatch': 'Electronics', 'Headphones': 'Electronics',
    'Blender': 'Home', 'Microwave': 'Home', 'Vacuum': 'Home', 'Lamp': 'Home',
    'Tennis Racket': 'Sports', 'Basketball': 'Sports',
    'Yoga Mat': 'Sports', 'Football': 'Sports',
    'Shoes': 'Clothing', 'T-shirt': 'Clothing', 'Jacket': 'Clothing', 'Jeans': 'Clothing',
    'Science': 'Books', 'Biography': 'Books', 'Comics': 'Books', 'Fiction': 'Books'
}
df['category'] = df['product'].map(categories).astype('string')

# 5. Remove duplicates; keep the correct gross total in conflicting copies
df = df.drop_duplicates().copy()
for _, group in df.groupby(['id', 'order_id'], dropna=False):
    if len(group) > 1:
        assert len(group.drop(columns='total').drop_duplicates()) == 1
        q = pd.to_numeric(group['quantity'], errors='coerce')
        p = pd.to_numeric(group['price'], errors='coerce')
        t = pd.to_numeric(group['total'], errors='coerce')
        correct = (q > 0) & (p > 0) & ((q * p - t).abs() <= 0.005)
        assert correct.sum() == 1
        df = df.drop(group.index[~correct.fillna(False)])

# 6. Repair known text errors and convert numeric columns
# Assume 4a is a typing error. Unreadable values become missing.
df['quantity'] = df['quantity'].str.strip().replace({'4a': '4'})
df['price'] = df['price'].str.strip().replace({'four hundred': '400'})
df['price'] = df['price'].str.strip('$')
for column in ['quantity', 'price', 'total']:
    df[column] = pd.to_numeric(df[column], errors='coerce').astype('Float64')
df['id'] = pd.to_numeric(df['id'], errors='raise').astype('Int64')

# 7. Correct negative quantities and mark invalid prices as missing
# Negative quantities are assumed to be sign-entry errors.
df.loc[df['quantity'] % 1 != 0, 'quantity'] = pd.NA
df['quantity'] = df['quantity'].abs().astype('Int64')
df.loc[df['price'] <= 0, 'price'] = pd.NA

# 8. Detect extreme prices: above 5 times the median of at least 3 peers
# Use original valid prices of the same product, excluding the current row.
valid_prices = df['price'].copy()
for i in df.index[valid_prices.notna()]:
    peers = valid_prices[(df['product'] == df.at[i, 'product']) & (df.index != i)].dropna()
    if len(peers) >= 3 and valid_prices[i] > 5 * peers.median():
        df.at[i, 'price'] = pd.NA

# 9. Estimate missing prices using the mean of the corrected category
# Include valid prices even when quantity is unknown. Never invent quantities.
category_stats = df.groupby('category')['price'].agg(['count', 'mean'])
category_mean = category_stats['mean']
missing_price = df['price'].isna() & (df['quantity'] > 0)
estimates = df.loc[missing_price, 'category'].map(category_mean).round(2)
df.loc[missing_price, 'price'] = estimates
print('\nEstimated prices:', estimates.notna().sum())
print('\nCategory price averages:\n', category_mean.round(2))

# 10. Recalculate gross totals (before possible discounts)
# If quantity or price is missing, total remains missing automatically.
df['total'] = (df['quantity'] * df['price']).round(2).astype('Float64')

# 11. Validate the cleaned data
assert df['id'].is_unique and df['order_id'].is_unique
assert df['category'].notna().all()
assert df['category'].eq(df['product'].map(categories)).all()
assert (df['quantity'].dropna() >= 0).all()
assert (df['price'].dropna() > 0).all()
known = df['quantity'].notna() & df['price'].notna()
assert df.loc[~known, 'total'].isna().all()
assert ((df.loc[known, 'quantity'] * df.loc[known, 'price'] - df.loc[known, 'total']).abs() < 0.005).all()
assert df.columns.tolist() == raw.columns.tolist()
print('\nAfter cleaning:', df.shape)
print(df.dtypes)
print('\nRemaining missing values:\n', df.isna().sum())

# 12. Export only the original 11 columns
# CSV stores dates as YYYY-MM-DD; Pandas keeps datetime during processing.
df.sort_values('id').to_csv(base / 'data/cleaned_data.csv', index=False,
                            date_format='%Y-%m-%d', float_format='%.2f')
print('\nCleaned data exported successfully.')
