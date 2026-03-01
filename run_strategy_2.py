import pandas as pd
import matplotlib.pyplot as plt
from framework.engine import BacktestEngine
from framework.metrics import calculate_metrics, print_metrics
from strategies.strategy_2 import DeribitOptionStrategy

if __name__ == "__main__":
    print("Loading data for Strategy 2...")
    btc_df = pd.read_csv('data/btc_daily.csv')
    dvol_df = pd.read_csv('data/dvol_daily.csv')
    
    start_date = dvol_df['timestamp'].iloc[0]
    end_date = dvol_df['timestamp'].iloc[-1]
    
    engine = BacktestEngine(start_date=start_date, end_date=end_date, initial_cash=10000.0)
    engine.add_data('btc', btc_df)
    engine.add_data('dvol', dvol_df)
    
    strategy = DeribitOptionStrategy(ivp_threshold=70.0, dvol_multiplier=2.5, max_contract_days=3)
    engine.set_strategy(strategy)
    
    print(f"\nRunning Backtest for Strategy 2 ({start_date[:10]} to {end_date[:10]})...")
    history = engine.run()
    
    if len(history) == 0:
        print("No history generated.")
    else:
        metrics = calculate_metrics(history, initial_cash=10000.0)
        print_metrics(metrics)
        
        plt.figure(figsize=(12, 6))
        plt.plot(history['date'], history['total_value'], label='Total Portfolio Value (USDT)', color='purple')
        plt.plot(history['date'], history['close_price'] / history['close_price'].iloc[0] * 10000, 
                 label='BTC Benchmark (Scaled)', color='orange', alpha=0.6)
        plt.title("Strategy 2: Deribit Options Seller (IVP/SKEW/DVOL)")
        plt.xlabel("Date")
        plt.ylabel("USDT Value")
        plt.legend()
        plt.grid()
        plt.tight_layout()
        plt.savefig('result_strategy2.png')
        print("Performance plot saved to result_strategy2.png")
