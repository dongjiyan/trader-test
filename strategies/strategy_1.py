import pandas as pd
from strategies.base import BaseStrategy

class DynamicRebalanceStrategy(BaseStrategy):
    """
    策略1: 恐慌贪婪再平衡
    C = 最近7天的恐慌贪婪指数平均值
    D = 0.5 + 0.5 * (1 - C/100) (目标仓位权重)
    权重偏差 > 0.05 时调仓
    """
    def __init__(self, deviation_threshold=0.05):
        super().__init__()
        self.deviation_threshold = deviation_threshold
        
    def on_init(self):
        # 初始默认买入D所需份额可能在on_bar进行
        print(f"Strategy 1 Initialized. Deviation Threshold: {self.deviation_threshold}")

    def on_bar(self, current_data):
        if 'fng' not in current_data or current_data['fng'] is None:
            return
            
        fng_row = current_data['fng']
        if pd.isna(fng_row.get('ma7', pd.NA)):
            return
            
        c_val = fng_row['ma7']
        # D = 0.5 + 0.5*(1-C/100) => 极端恐惧(C小)，D大，买入BTC；极端贪婪(C大)，D小，卖出BTC
        d_val = 0.5 + 0.5 * (1 - c_val / 100.0)
        
        # Calculate current weight
        total_value = self.ctx.total_value()
        if total_value <= 0:
            return
            
        current_btc_value = self.ctx.spot_holdings * self.ctx.current_price
        current_weight = current_btc_value / total_value
        
        if abs(current_weight - d_val) > self.deviation_threshold:
            print(f"[{self.ctx.current_date.strftime('%Y-%m-%d')}] FNG_MA7: {c_val:.1f} | 目标权重: {d_val:.2f} | 现权重: {current_weight:.2f} -> 触发调仓")
            self.order_target_percent('btc', d_val)
