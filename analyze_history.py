import pandas as pd
import numpy as np

# The file is semicolon-separated and has a header
file_path = '/home/ubuntu/upload/2341644.history.csv'

try:
    df = pd.read_csv(file_path, sep=';', decimal='.', parse_dates=[0, 7], header=0)
except Exception as e:
    print(f"Error reading CSV: {e}")
    exit()

# Rename columns for clarity
df.columns = ['OpenTime', 'Type', 'Volume', 'Symbol', 'OpenPrice', 'SL', 'TP', 'CloseTime', 'ClosePrice', 'Commission', 'Swap', 'Profit', 'Comment']

# Convert relevant columns to numeric, coercing errors
df['Volume'] = pd.to_numeric(df['Volume'], errors='coerce')
df['Profit'] = pd.to_numeric(df['Profit'], errors='coerce')
df['OpenPrice'] = pd.to_numeric(df['OpenPrice'], errors='coerce')
df['ClosePrice'] = pd.to_numeric(df['ClosePrice'], errors='coerce')

# Filter out non-trade rows (e.g., deposits, withdrawals, if any)
df = df[df['Type'].isin(['Buy', 'Sell'])]

# --- 1. Identify Symbols and Timeframe (M15 or H1) ---
symbols = df['Symbol'].unique()
print(f"Symbols traded: {', '.join(symbols)}")

# Calculate trade duration to infer potential timeframe (M15/H1)
df['Duration'] = (df['CloseTime'] - df['OpenTime']).dt.total_seconds() / 60 # in minutes
avg_duration = df['Duration'].mean()
print(f"Average trade duration: {avg_duration:.2f} minutes")

# --- 2. Analyze Lot Sizing (Martingale/Grid) ---
# Group by Symbol and analyze lot progression
lot_analysis = {}
for symbol in symbols:
    symbol_trades = df[df['Symbol'] == symbol].sort_values(by='OpenTime')
    
    # Identify trade series by looking for increasing lot sizes followed by a reset
    volumes = symbol_trades['Volume'].tolist()
    
    # Simple check for lot multiplier
    if len(volumes) > 1:
        lot_ratios = [volumes[i+1] / volumes[i] for i in range(len(volumes) - 1) if volumes[i] > 0]
        # Filter for ratios greater than 1 (martingale/grid progression)
        martingale_ratios = [r for r in lot_ratios if r > 1.0]
        
        if martingale_ratios:
            # Calculate the most common lot multiplier
            # Round to two decimal places for comparison
            ratios_rounded = np.round(martingale_ratios, 2)
            unique_ratios, counts = np.unique(ratios_rounded, return_counts=True)
            most_common_ratio = unique_ratios[np.argmax(counts)]
            
            # Find the initial lot size (smallest lot)
            initial_lot = symbol_trades['Volume'].min()
            
            lot_analysis[symbol] = {
                'Initial Lot': initial_lot,
                'Most Common Multiplier': most_common_ratio,
                'Max Lot': symbol_trades['Volume'].max(),
                'Total Trades': len(symbol_trades)
            }

print("\nLot Sizing Analysis (Martingale/Grid):")
for symbol, data in lot_analysis.items():
    print(f"Symbol: {symbol}")
    print(f"  Initial Lot: {data['Initial Lot']}")
    print(f"  Most Common Multiplier: {data['Most Common Multiplier']:.2f}")
    print(f"  Max Lot: {data['Max Lot']}")
    print(f"  Total Trades: {data['Total Trades']}")

# --- 3. Analyze Distance and Take Profit (TP) ---
# We'll focus on EURUSD as an example for distance and TP
target_symbol = 'EURUSD'
eurusd_trades = df[df['Symbol'] == target_symbol].sort_values(by='OpenTime')

# Calculate distance between consecutive trades of the same type (Buy/Sell)
def calculate_distances(trades):
    distances = []
    for i in range(1, len(trades)):
        # Check if the trades are part of a series (same type, close time is close)
        # A simple way to check for a series is to see if the previous trade was not closed yet
        # However, the history file only shows closed trades.
        # A better proxy for a grid is consecutive trades of the same type with increasing volume.
        
        # Let's look at the distance between consecutive trades of the same type
        if trades.iloc[i]['Type'] == trades.iloc[i-1]['Type']:
            distance = abs(trades.iloc[i]['OpenPrice'] - trades.iloc[i-1]['OpenPrice'])
            distances.append(distance)
    return distances

buy_distances = calculate_distances(eurusd_trades[eurusd_trades['Type'] == 'Buy'])
sell_distances = calculate_distances(eurusd_trades[eurusd_trades['Type'] == 'Sell'])

# Convert distances to pips (assuming 5-digit broker, 1 pip = 0.0001)
# For EURUSD, 1 pip = 0.0001. For XAUUSD, 1 pip = 0.01 (assuming standard MT5 Gold pricing)
def to_pips(symbol, price_diff):
    if 'USD' in symbol: # Most forex pairs
        return round(price_diff * 10000, 0)
    elif 'XAU' in symbol: # Gold
        return round(price_diff * 100, 0)
    return round(price_diff * 10000, 0) # Default

# Analyze TP by looking at the profit of the last trade in a series
# A series is typically closed together. We can identify a series by a block of trades closed at the same time.
eurusd_trades['CloseGroup'] = eurusd_trades['CloseTime'].astype(str)
close_groups = eurusd_trades.groupby('CloseGroup')

tp_pips = []
for name, group in close_groups:
    # A series is a group of trades closed at the same time
    if len(group) > 1:
        # The TP is the distance from the average entry price to the close price
        # Or, the profit of the last trade in the series
        
        # Let's look at the total profit of the group and the total volume
        total_profit = group['Profit'].sum()
        total_volume = group['Volume'].sum()
        
        # Calculate the average close price
        close_price = group['ClosePrice'].iloc[0]
        
        # Calculate the weighted average open price
        weighted_open_price = (group['OpenPrice'] * group['Volume']).sum() / total_volume
        
        # Calculate the TP in price difference
        price_diff = abs(close_price - weighted_open_price)
        
        # Convert to pips
        tp_pips.append(to_pips(target_symbol, price_diff))

print(f"\nEURUSD Grid Distances (in pips):")
buy_pips = [to_pips(target_symbol, d) for d in buy_distances]
sell_pips = [to_pips(target_symbol, d) for d in sell_distances]
print(f"  Buy Distances (pips): {sorted(buy_pips)}")
print(f"  Sell Distances (pips): {sorted(sell_pips)}")
print(f"  Most common Buy Distance: {pd.Series(buy_pips).mode().tolist()}")
print(f"  Most common Sell Distance: {pd.Series(sell_pips).mode().tolist()}")

print(f"\nEURUSD Take Profit Analysis (in pips):")
# Filter out 0 pips (likely single trades or manual close)
tp_pips_filtered = [p for p in tp_pips if p > 0]
print(f"  Calculated TPs (pips): {sorted(tp_pips_filtered)}")
print(f"  Most common TP: {pd.Series(tp_pips_filtered).mode().tolist()}")

# --- 4. Analyze XAUUSD (Gold) trades for specific settings ---
xauusd_trades = df[df['Symbol'] == 'XAUUSD'].sort_values(by='OpenTime')
xauusd_trades['PriceDiff'] = abs(xauusd_trades['ClosePrice'] - xauusd_trades['OpenPrice'])
xauusd_trades['Pips'] = xauusd_trades.apply(lambda row: to_pips(row['Symbol'], row['PriceDiff']), axis=1)

# Look for a fixed TP/SL
xauusd_pips = xauusd_trades[xauusd_trades['Pips'] > 0]['Pips'].tolist()
print(f"\nXAUUSD Pips Analysis (in pips):")
print(f"  Calculated Pips: {sorted(xauusd_pips)}")
print(f"  Most common Pips: {pd.Series(xauusd_pips).mode().tolist()}")

# Look for lot progression in XAUUSD
xauusd_volumes = xauusd_trades['Volume'].tolist()
if len(xauusd_volumes) > 1:
    xauusd_ratios = [xauusd_volumes[i+1] / xauusd_volumes[i] for i in range(len(xauusd_volumes) - 1) if xauusd_volumes[i] > 0]
    xauusd_martingale_ratios = [r for r in xauusd_ratios if r > 1.0]
    
    if xauusd_martingale_ratios:
        ratios_rounded = np.round(xauusd_martingale_ratios, 2)
        unique_ratios, counts = np.unique(ratios_rounded, return_counts=True)
        most_common_ratio = unique_ratios[np.argmax(counts)]
        
        print(f"  XAUUSD Initial Lot: {xauusd_trades['Volume'].min()}")
        print(f"  XAUUSD Most Common Multiplier: {most_common_ratio:.2f}")
        print(f"  XAUUSD Max Lot: {xauusd_trades['Volume'].max()}")
        
# --- 5. Analyze Trading Hours ---
df['OpenHour'] = df['OpenTime'].dt.hour
df['CloseHour'] = df['CloseTime'].dt.hour
trading_hours = df['OpenHour'].value_counts().sort_index()
print("\nTrading Hours (Open Time):")
print(trading_hours)

