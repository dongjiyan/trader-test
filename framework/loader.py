import requests
import pandas as pd
from datetime import datetime
import time

class DataLoader:
    @staticmethod
    def fetch_binance_klines(symbol='BTCUSDT', interval='1d', start_time_ms=None, end_time_ms=None, limit=1000):
        url = "https://api.binance.com/api/v3/klines"
        all_data = []
        current_start = start_time_ms
        
        while True:
            params = {
                'symbol': symbol,
                'interval': interval,
                'limit': limit
            }
            if current_start:
                params['startTime'] = current_start
            if end_time_ms:
                params['endTime'] = end_time_ms
                
            resp = requests.get(url, params=params)
            if resp.status_code != 200:
                print(f"Error fetching Binance data: {resp.text}")
                break
                
            data = resp.json()
            if not data:
                break
                
            all_data.extend(data)
            
            # Binance returns up to 'limit' points. If we got less, we're done.
            if len(data) < limit:
                break
                
            # Update start time for next batch (last timestamp + 1ms)
            current_start = data[-1][0] + 1
            time.sleep(0.1) # rate limit
            print(f"Fetched {len(all_data)} klines so far...")
            
        if not all_data:
            return pd.DataFrame()
            
        columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 
                   'close_time', 'quote_asset_volume', 'number_of_trades', 
                   'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore']
        df = pd.DataFrame(all_data, columns=columns)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = df[col].astype(float)
            
        return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]

    @staticmethod
    def fetch_fng_index(limit=0):
        # Alternative.me limit=0 means fetch all available data
        url = f"https://api.alternative.me/fng/?limit={limit}"
        resp = requests.get(url)
        if resp.status_code != 200:
            print(f"Error fetching FNG data: {resp.text}")
            return pd.DataFrame()
            
        data = resp.json().get('data', [])
        if not data:
            return pd.DataFrame()
            
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'].astype(int), unit='s')
        df['value'] = df['value'].astype(float)
        # The API returns latest first, let's sort it by time ascending
        df = df.sort_values(by='timestamp').reset_index(drop=True)
        return df[['timestamp', 'value', 'value_classification']]
