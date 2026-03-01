import pandas as pd
from datetime import datetime
from framework.options import black_scholes

class Context:
    def __init__(self, initial_cash):
        self.cash = initial_cash  # in USDT (U-本位)
        self.spot_holdings = 0.0  # in BTC
        self.options_positions = [] # List of explicit contracts
        
        self.current_date = None
        self.current_price = 0.0
        self.current_iv = 0.5 # Default 50%
        self.history = []  
        
    def total_value(self):
        # 现货 + 现金
        val = self.cash + self.spot_holdings * self.current_price
        
        # 期权未实现盈亏及期权费影响估值
        # 如果开仓时收取了权利金(已记入 cash/spot)，现在期权负债要加其浮动盈亏（负号已在pnl中有体现）
        for opt in self.options_positions:
            val += opt.pnl_usd(self.current_price, self.current_iv)
        return val

class BacktestEngine:
    def __init__(self, start_date, end_date, initial_cash=10000.0):
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)
        self.ctx = Context(initial_cash)
        self.data_feeds = {}
        self.strategy = None
        
    def add_data(self, name, df):
        # expects df with 'timestamp' column
        df = df.copy()
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
        # Ensure it's sorted
        df.sort_index(inplace=True)
        # Deduplicate index if any
        df = df[~df.index.duplicated(keep='last')]
        self.data_feeds[name] = df
        
    def set_strategy(self, strategy_impl):
        self.strategy = strategy_impl
        self.strategy.ctx = self.ctx
        self.strategy.engine = self
        if hasattr(self.strategy, 'on_init'):
            self.strategy.on_init()
        
    def process_options_daily(self):
        # Update dates for options
        active_options = []
        for opt in self.ctx.options_positions:
            opt.advance_day()
            if opt.is_expired():
                # Settlement logic
                pnl = opt.settlement(self.ctx.current_price, self.ctx.current_iv)
                # Realize PnL based on margin currency
                if opt.margin_currency == 'U':
                    self.ctx.cash += pnl
                elif opt.margin_currency == 'B':
                    btc_pnl = pnl / self.ctx.current_price
                    self.ctx.spot_holdings += btc_pnl
            else:
                active_options.append(opt)
        self.ctx.options_positions = active_options
        
    def run(self):
        if 'btc' not in self.data_feeds:
            raise ValueError("Must provide 'btc' data feed for pricing")
            
        btc_feed = self.data_feeds['btc']
        timeline = btc_feed.loc[self.start_date:self.end_date].index
        
        for current_time in timeline:
            self.ctx.current_date = current_time
            self.ctx.current_price = btc_feed.loc[current_time, 'close']
            
            if 'dvol' in self.data_feeds and current_time in self.data_feeds['dvol'].index:
                self.ctx.current_iv = self.data_feeds['dvol'].loc[current_time, 'close'] / 100.0
            
            # End of day options settlement
            self.process_options_daily()
            
            daily_data = {}
            for name, feed in self.data_feeds.items():
                if current_time in feed.index:
                    daily_data[name] = feed.loc[current_time]
                else:
                    daily_data[name] = None
                    
            if self.strategy:
                self.strategy.on_bar(daily_data)
                
            self.ctx.history.append({
                'date': current_time,
                'cash': self.ctx.cash,
                'spot_value': self.ctx.spot_holdings * self.ctx.current_price,
                'total_value': self.ctx.total_value(),
                'close_price': self.ctx.current_price,
            })
            
        return pd.DataFrame(self.ctx.history)
