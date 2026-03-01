import pandas as pd
import numpy as np

def calculate_metrics(history_df, initial_cash=10000.0):
    if len(history_df) == 0:
        return {}
        
    history_df = history_df.copy()
    history_df['daily_return'] = history_df['total_value'].pct_change()
    
    total_days = (history_df['date'].iloc[-1] - history_df['date'].iloc[0]).days
    if total_days <= 0:
        total_days = 1
        
    total_return = (history_df['total_value'].iloc[-1] / initial_cash) - 1.0
    
    # standard annualizing formula
    annualized_return = (1 + total_return) ** (365.0 / total_days) - 1.0
    monthly_return = (1 + total_return) ** (30.0 / total_days) - 1.0
    
    history_df['cum_max'] = history_df['total_value'].cummax()
    history_df['drawdown'] = (history_df['cum_max'] - history_df['total_value']) / history_df['cum_max']
    max_drawdown = history_df['drawdown'].max()
    
    # Calculate Sharpe Ratio roughly (assuming risk free rate = 0)
    # Annualized volatility
    if len(history_df) > 1:
        daily_volatility = history_df['daily_return'].std()
        annualized_volatility = daily_volatility * np.sqrt(365)
        sharpe_ratio = annualized_return / annualized_volatility if annualized_volatility > 0 else 0
    else:
        annualized_volatility = 0
        sharpe_ratio = 0
        
    metrics = {
        'initial_cash': initial_cash,
        'final_value': history_df['total_value'].iloc[-1],
        'total_return_%': total_return * 100,
        'annualized_return_%': annualized_return * 100,
        'monthly_return_%': monthly_return * 100,
        'max_drawdown_%': max_drawdown * 100,
        'sharpe_ratio': sharpe_ratio,
        'total_days': total_days
    }
    
    return metrics

def print_metrics(metrics):
    print("=" * 40)
    print("BACKTEST RESULTS")
    print("=" * 40)
    for k, v in metrics.items():
        if isinstance(v, float):
            print(f"{k}: {v:.2f}")
        else:
            print(f"{k}: {v}")
    print("=" * 40)
