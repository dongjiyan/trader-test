import os
import time
from datetime import datetime
from framework.loader import DataLoader

DATA_DIR = "data"

def init_data():
    os.makedirs(DATA_DIR, exist_ok=True)
    
    print("Fetching BTC daily close prices (since 2021)...")
    start_time = int(datetime(2021, 1, 1).timestamp() * 1000)
    end_time = int(time.time() * 1000)
    btc_df = DataLoader.fetch_binance_klines(symbol='BTCUSDT', interval='1d', start_time_ms=start_time, end_time_ms=end_time)
    
    btc_file = os.path.join(DATA_DIR, "btc_daily.csv")
    btc_df.to_csv(btc_file, index=False)
    print(f"Saved {len(btc_df)} BTC daily records to {btc_file}")
    
    print("\nFetching Alternative.me FNG Index (All)...")
    fng_df = DataLoader.fetch_fng_index(limit=0)
    
    fng_file = os.path.join(DATA_DIR, "fng_daily.csv")
    fng_df.to_csv(fng_file, index=False)
    print(f"Saved {len(fng_df)} FNG records to {fng_file}")

if __name__ == "__main__":
    init_data()
