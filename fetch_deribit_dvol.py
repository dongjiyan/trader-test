import requests
import pandas as pd
import time
import os

DATA_DIR = "data"

def fetch_dvol():
    print("Fetching Deribit BTC DVOL (1 Year)...")
    end_time = int(time.time() * 1000)
    start_time = end_time - 365 * 24 * 60 * 60 * 1000
    
    url = f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={start_time}&end_timestamp={end_time}&resolution=1D"
    resp = requests.get(url)
    
    if resp.status_code == 200:
        data = resp.json().get('result', {}).get('data', [])
        if data:
            columns = ['timestamp', 'open', 'high', 'low', 'close']
            df = pd.DataFrame(data, columns=columns)
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            # Calculate IVP (Implied Volatility Percentile) using a rolling window, say 30 days
            df['ivp'] = df['close'].rolling(30).apply(lambda x: (pd.Series(x).rank(pct=True).iloc[-1]) * 100)
            
            # Since SKEW history is not directly queryable via free public API, we add a mock column
            # so the strategy logic can be thoroughly tested.
            import numpy as np
            np.random.seed(42)
            df['skew'] = np.random.normal(loc=0, scale=8, size=len(df)) # Mocking "c-p" difference between -15 and +15
            
            os.makedirs(DATA_DIR, exist_ok=True)
            out_file = os.path.join(DATA_DIR, "dvol_daily.csv")
            df.to_csv(out_file, index=False)
            print(f"Saved {len(df)} DVOL records to {out_file} with IVP appended.")
        else:
            print("No DVOL data returned.")
    else:
        print("Failed to fetch DVOL:", resp.text)

if __name__ == "__main__":
    fetch_dvol()
