class BaseStrategy:
    def __init__(self):
        self.ctx = None
        self.engine = None
        
    def order_target_percent(self, asset, target_pct):
        """
        Adjusts the portfolio to hold target_pct weight of the given asset.
        Supports 'btc' spot via cash balance for now.
        """
        if asset != 'btc':
            raise NotImplementedError("Only btc spot is supported for order_target_percent")
            
        target_value = self.ctx.total_value() * target_pct
        current_value = self.ctx.spot_holdings * self.ctx.current_price
        diff_value = target_value - current_value
        
        # Simple transaction fee simulation could be added here
        # fee_rate = 0.001
        
        if diff_value > 0:
            # Buy BTC
            if self.ctx.cash < diff_value:
                # Need strictly less than cash available
                diff_value = self.ctx.cash
                
            if diff_value > 0 and self.ctx.current_price > 0:
                btc_to_buy = diff_value / self.ctx.current_price
                self.ctx.spot_holdings += btc_to_buy
                self.ctx.cash -= diff_value
                # print(f"[{self.ctx.current_date.date()}] BUY {btc_to_buy:.4f} BTC at {self.ctx.current_price:.2f}")
                
        elif diff_value < 0:
            # Sell BTC
            btc_to_sell = abs(diff_value) / self.ctx.current_price
            if btc_to_sell > self.ctx.spot_holdings:
                btc_to_sell = self.ctx.spot_holdings
                
            if btc_to_sell > 0:
                value_sold = btc_to_sell * self.ctx.current_price
                self.ctx.spot_holdings -= btc_to_sell
                self.ctx.cash += value_sold
                # print(f"[{self.ctx.current_date.date()}] SELL {btc_to_sell:.4f} BTC at {self.ctx.current_price:.2f}")

    def on_init(self):
        """Hook for setup logic when attached to engine"""
        pass

    def on_bar(self, current_data):
        """Hook called per day/interval with current data streams"""
        pass
