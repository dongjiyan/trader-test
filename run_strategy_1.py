import pandas as pd
import matplotlib.pyplot as plt
from framework.engine import BacktestEngine
from framework.metrics import calculate_metrics, print_metrics
from strategies.strategy_1 import DynamicRebalanceStrategy

if __name__ == "__main__":
    print("Loading data...")
    btc_df = pd.read_csv('data/btc_daily.csv')
    fng_df = pd.read_csv('data/fng_daily.csv')
    
    # Pre-calculate MA7 for FNG
    fng_df['timestamp'] = pd.to_datetime(fng_df['timestamp'])
    fng_df = fng_df.sort_values('timestamp')
    fng_df['ma7'] = fng_df['value'].rolling(window=7).mean()
    
    # 策略1 回测从 2021-01-01 起至今
    start_date = '2021-01-01'
    # end_date = pd.Timestamp.now().strftime('%Y-%m-%d')
    end_date = '2025-12-31' # effectively up to whatever max we fetched
    
    engine = BacktestEngine(start_date=start_date, end_date=end_date, initial_cash=10000.0)
    engine.add_data('btc', btc_df)
    engine.add_data('fng', fng_df)
    
    strategy = DynamicRebalanceStrategy(deviation_threshold=0.05)
    engine.set_strategy(strategy)
    
    print("\nRunning Backtest for Strategy 1...")
    history = engine.run()
    
    if len(history) == 0:
        print("No history generated, check data feeds.")
    else:
        metrics = calculate_metrics(history, initial_cash=10000.0)
        print_metrics(metrics)
        
        # Save performance plot
        plt.figure(figsize=(12, 6))
        plt.plot(history['date'], history['total_value'], label='Portfolio Total Value (USDT)', color='blue')
        plt.plot(history['date'], history['close_price'] / history['close_price'].iloc[0] * 10000, 
                 label='BTC Benchmark (Scaled)', color='orange', alpha=0.6)
        plt.title("Strategy 1: F&G Spot Dynamic Rebalance")
        plt.xlabel("Date")
        plt.ylabel("USDT Value")
        plt.legend()
        plt.grid()
        plt.tight_layout()
        plt.savefig('result_strategy1.png')
        print("Performance plot saved to result_strategy1.png")
