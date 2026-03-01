import numpy as np
from scipy.stats import norm

def black_scholes(S, K, T, r, sigma, option_type='call'):
    """
    Calculate the Black-Scholes theoretical price.
    S: Spot price
    K: Strike price
    T: Time to maturity (in years)
    r: Risk-free rate
    sigma: Implied volatility (decimal, e.g., 0.50 for 50%)
    option_type: 'call' or 'put'
    
    Returns option price in USD.
    """
    if T <= 0:
        return max(S - K, 0) if option_type == 'call' else max(K - S, 0)
        
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    
    if option_type == 'call':
        price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    elif option_type == 'put':
        price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
    else:
        raise ValueError("option_type must be 'call' or 'put'")
        
    return price

class OptionPosition:
    def __init__(self, option_type, S_open, K, T_days, r, sigma, contract_size_btc, premium_usd, is_seller=True, margin_currency='U'):
        """
        margin_currency: 'U' for USDT margined (Put usually), 'B' for BTC margined (Call cover usually)
        """
        self.option_type = option_type
        self.S_open = S_open
        self.K = K
        self.T_days = T_days
        self.days_passed = 0
        self.r = r
        self.sigma = sigma  # fixed for simplicity or can be updated dynamically
        
        self.contract_size_btc = contract_size_btc
        self.premium_usd = premium_usd
        self.is_seller = is_seller
        self.margin_currency = margin_currency

    def is_expired(self):
        return self.days_passed >= self.T_days

    def advance_day(self):
        self.days_passed += 1

    def days_remaining(self):
        return max(0, self.T_days - self.days_passed)

    def current_price_usd(self, current_S, current_sigma=None):
        if self.is_expired():
            # intrinsic value
            if self.option_type == 'call':
                val = max(current_S - self.K, 0)
            else:
                val = max(self.K - current_S, 0)
            return val
            
        T_years = self.days_remaining() / 365.0
        sig = current_sigma if current_sigma is not None else self.sigma
        return black_scholes(current_S, self.K, T_years, self.r, sig, self.option_type)

    def pnl_usd(self, current_S, current_sigma=None):
        # Current value of one contract option
        current_value = self.current_price_usd(current_S, current_sigma)
        
        # If we are seller, we received premium initially. Value is a liability.
        if self.is_seller:
            return (self.premium_usd - current_value) * self.contract_size_btc
        else:
            return (current_value - self.premium_usd) * self.contract_size_btc

    def settlement(self, current_S, current_sigma=None):
        # Final Pnl upon expiry
        return self.pnl_usd(current_S, current_sigma)
