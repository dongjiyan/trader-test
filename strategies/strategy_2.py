import math
import pandas as pd
from strategies.base import BaseStrategy
from framework.options import OptionPosition, black_scholes

class DeribitOptionStrategy(BaseStrategy):
    """
    策略2: 基于 Deribit DVOL, IVP, SKEW 的期权卖方策略
    - IVP > 70 启动，IVP < 70 停止交易
    - DVOL / 20 * 2.5 确定行权偏离度
    - c-p (SKEW) < 5 卖 3 天的 PUT，结算 U 收益
    - c-p (SKEW) > 5 卖 3 天的 CALL（备兑），结算 B 收益
    """
    def __init__(self, ivp_threshold=70.0, dvol_multiplier=2.5, max_contract_days=3):
        super().__init__()
        self.ivp_threshold = ivp_threshold
        self.dvol_multiplier = dvol_multiplier
        self.max_contract_days = max_contract_days
        
    def on_init(self):
        print(f"Strategy 2 Initialized. Wait for IVP > {self.ivp_threshold}")
        # To sell covered calls we need BTC. Let's allocate 50% initial capital to Spot BTC initially to act as cover base
        self.order_target_percent('btc', 0.5)

    def on_bar(self, data):
        if 'dvol' not in data or data['dvol'] is None:
            return
            
        dvol_row = data['dvol']
        if pd.isna(dvol_row.get('ivp')):
            return
            
        ivp = dvol_row['ivp']
        dvol_val = dvol_row['close']
        skew = dvol_row['skew']
        
        # Check active options. Do we already have open options?
        # Strategy usually avoids selling another if one is already open, or maybe stacks them.
        # Let's cap at max 1 active option to not overleverage and make tracking clean.
        if len(self.ctx.options_positions) > 0:
            return
            
        # Stopping condition is passive: if ivp < 70, we simply don't open new ones.
        if ivp < self.ivp_threshold:
            return
            
        current_S = self.ctx.current_price
        
        # Determine Strike Offset Distance = DVOL / 20 * 2.5 (%)
        offset_pct = (dvol_val / 20.0 * self.dvol_multiplier) / 100.0
        
        # Risk free rate approx 0% for simple simulation
        r = 0.0 
        sigma = self.ctx.current_iv  # dvol is approx annualized implied vol
        
        if skew < 5:
            # Sell PUT -> Cash margin
            K_put = current_S * (1 - offset_pct)
            
            # Since margin is U, we can allocate a portion of our cash to cash-secured put
            # Let's say we sell 1 contract equivalent to 1 BTC if we have cash, or just fully allocate cash
            if self.ctx.cash <= 0:
                return
            
            # Number of BTC we can cover with our cash
            contract_sz = self.ctx.cash / K_put 
            
            # Price the theoretical premium we receive
            premium_usd = black_scholes(current_S, K_put, self.max_contract_days/365.0, r, sigma, 'put')
            
            # Add to cash
            self.ctx.cash += premium_usd * contract_sz
            
            opt = OptionPosition(
                option_type='put', S_open=current_S, K=K_put, T_days=self.max_contract_days, 
                r=r, sigma=sigma, contract_size_btc=contract_sz, premium_usd=premium_usd, 
                is_seller=True, margin_currency='U'
            )
            self.ctx.options_positions.append(opt)
            # print(f"[{self.ctx.current_date.date()}] Sell PUT @ {K_put:.0f} (Spot: {current_S:.0f}), Prm: {premium_usd:.1f}x{contract_sz:.2f}, IVP: {ivp:.1f}")
            
        elif skew > 5:
            # Sell CALL -> Covered Call (BTC margin)
            K_call = current_S * (1 + offset_pct)
            
            if self.ctx.spot_holdings <= 0:
                return
                
            contract_sz = self.ctx.spot_holdings
            
            premium_usd = black_scholes(current_S, K_call, self.max_contract_days/365.0, r, sigma, 'call')
            
            # B margin usually collects premium in BTC, let's translate USD premium into BTC spot
            btc_premium = premium_usd * contract_sz / current_S
            self.ctx.spot_holdings += btc_premium
            
            opt = OptionPosition(
                option_type='call', S_open=current_S, K=K_call, T_days=self.max_contract_days,
                r=r, sigma=sigma, contract_size_btc=contract_sz, premium_usd=premium_usd,
                is_seller=True, margin_currency='B'
            )
            self.ctx.options_positions.append(opt)
            # print(f"[{self.ctx.current_date.date()}] Sell CALL @ {K_call:.0f} (Spot: {current_S:.0f}), Prm_BTC: {btc_premium:.4f}, IVP: {ivp:.1f}")
