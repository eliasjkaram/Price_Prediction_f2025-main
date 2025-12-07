import os
import pandas as pd
import numpy as np
from datetime import datetime
import time
from multiprocessing import Process, Manager
from dotenv import load_dotenv
import json
from prediction.Config.vars import SPREAD_GETTER_DICT, SPREAD_DIVIDER_DICT, SPREAD_SEEKER_DICT, SPREAD_LIST
from .spread.spread import Divider, Combination_scorer
from scipy.stats import norm
import random
from sklearn.preprocessing import MinMaxScaler

load_dotenv(dotenv_path="prediction/.env")

# Storage options for AWS
storage_option = {
                    "key": os.getenv('AWS_ACCESS_KEY'),
                    "secret": os.getenv('SECRET_ACCESS_KEY')
                }

# Initialize Divider and Combination_Scorer
divider = Divider()
scorer = Combination_scorer()

class Spread_Getter:
    def __init__(self) -> None:
        pass
    
    def get_vertical_spread(self, combination_list, option_data, stock_data, start, ed):
        count = 0
        cur = -1
        for symbol, symbol_group in option_data.groupby('underlying'):
            cur += 1
            if cur < start:
                continue
            elif cur >= ed:
                break
            stock_price = stock_data[stock_data['symbol'] == symbol]['open']
            
            for expire, expire_group in symbol_group.groupby('expiration'):
                for option_type, type_group in expire_group.groupby('type'):
                    type_group = type_group.reset_index(drop=True)
                    length = len(type_group)
                    count += length * (length - 1) / 2
                    for i in range(length):
                        for j in range(i + 1, length):
                            t = scorer.vertical_combination_score(stock_price, type_group.iloc[i], type_group.iloc[j])
                            if len(t) > 0:
                                combination_first = ['VERTICAL', 'SELL', -1, symbol, type_group.iloc[i]['expiration'], type_group.iloc[i]['strike'], type_group.iloc[i]['type'], t[4], f'{t[0]}%', f'{t[1]}%', t[1], f'{t[2]}%', f'{t[3]}%', f'{abs(t[3] - t[2])}%', t[5]]
                                combination_second = ['', 'BUY', 1, symbol, type_group.iloc[j]['expiration'], type_group.iloc[j]['strike'], type_group.iloc[j]['type'], '', '', '', '', '', '', '', '']
                                combination_list.append([combination_first, combination_second])
            print (f'VERTICAL {symbol} is done')

    def get_butterfly_spread(self, combination_list, option_data, stock_data, start, ed):
        count = 0
        cur = -1
        for symbol, symbol_group in option_data.groupby('underlying'):
            cur += 1
            if cur < start:
                continue
            if cur >= ed:
                break
            stock_price = stock_data[stock_data['symbol'] == symbol]['open']
            
            for expire, expire_group in symbol_group.groupby('expiration'):
                for option_type, type_group in expire_group.groupby('type'):
                    type_group = type_group.reset_index(drop=True)
                    length = len(type_group)
                    count += length * (length - 1) / 2
                    for i in range(length):
                        for j in range(i + 1, length):
                            middle_strike = (type_group.iloc[i]['strike'] + type_group.iloc[j]['strike']) / 2
                            middle_option = type_group[type_group['strike'] == middle_strike]
                            if not middle_option.empty:
                                t = scorer.butterfly_combination_score(stock_price, type_group.iloc[i], middle_option.iloc[0], type_group.iloc[j])
                                if len(t) > 0:
                                    combination_first = ['BUTTERFLY', 'SELL', -1, symbol, type_group.iloc[i]['expiration'], type_group.iloc[i]['strike'], type_group.iloc[i]['type'], t[4], f'{t[0]}%', f'{t[1]}%', t[1], f'{t[2]}%', f'{t[3]}%', f'{abs(t[3] - t[2])}%', t[5]]
                                    combination_second = ['', 'BUY', 2, symbol, middle_option.iloc[0]['expiration'], middle_option.iloc[0]['strike'], middle_option.iloc[0]['type'], '', '', '', '', '', '', '', '']
                                    combination_third = ['', 'SELL', -1, symbol, type_group.iloc[j]['expiration'], type_group.iloc[j]['strike'], type_group.iloc[j]['type'], '', '', '', '', '', '', '', '']
                                    combination_list.append([combination_first, combination_second, combination_third])
            print (f'SPREAD {symbol} is done')
    def get_doublediagonal_spread(self, combination_list, option_data, stock_data, start, ed):

        return

    def spread_getter(self, spread_type, db_selection):
        # GET DATA
        print("downloading selected DB . . .")
        option_data = pd.read_csv(f"s3://stockproj/stockdb/options/{db_selection}options.csv",
                                  storage_options=storage_option)
        stock_data = pd.read_csv(f"s3://stockproj/stockdb/stocks/{db_selection}stocks.csv",
                                  storage_options=storage_option)
        # option_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\\2024-08-15options.csv")
        # stock_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\\2024-08-15stocks.csv")
        option_data = option_data[option_data['volume'] != 0]

        # GET DIVIDEN PART
        print("Dividing . . .")
        t = datetime.now()
        num_threads = 8
        match spread_type:
            case 'Vertical':
                dividen_part = divider.divider_two(option_data, num_threads)
            case 'Butterfly':
                dividen_part = divider.butterfly_divide(option_data, num_threads)
            case 'Double Diagonal':
                dividen_part = divider.doublediagonal_divide(option_data, num_threads)
            case 'Diagonal':
                dividen_part = divider.divider_two(option_data, num_threads)

        divide_duration = datetime.now() - t
        # GET SPREAD
        print("getting spreads . . .")
        manager = Manager()
        combination_list = manager.list()
        
        threads = []
        for i in range(num_threads):
            match spread_type:
                case 'Vertical':
                    thread = Process(target=self.get_vertical_spread, args=(combination_list, option_data, stock_data, dividen_part[i], dividen_part[i + 1]))
                case 'Butterfly':
                    thread = Process(target=self.get_butterfly_spread, args=(combination_list, option_data, stock_data, dividen_part[i], dividen_part[i + 1]))
                case 'Double Diagonal':
                    thread = Process(target=self.get_doublediagonal_spread, args=(combination_list, option_data, stock_data, dividen_part[i], dividen_part[i + 1]))
            
            thread.start()
            threads.append(thread)
        
        for thread in threads:
            thread.join()
        spread_getting_duration = datetime.now() - t - divide_duration
        combination_list = list(combination_list)
        # with open('tem.json', 'w') as f:
        #     json.dumps(combination_list, f)
        combination_list.sort(key=lambda x: x[0][10], reverse=True)

        new_list = []
        for combination in combination_list:
            new_list.extend(combination)

        # Build response dataframe
        print("Formatting response DataFrame . . .")
        column_names = ['Spread', 'Side', 'Qty', 'Symbol', 'Exp', 'Strike', 'Type', 'Mark', 'Prob Of Profit', 'Max Profit', 'PL/Margin', 'Front Vol', 'Back Vol', 'Vol Diff', 'Delta']
        combination_data = pd.DataFrame(new_list, columns=column_names)
        combination_data.to_csv(f"s3://stockproj/spreadresults/{db_selection}_{spread_type}.csv",
                                index=False,
                                storage_options=storage_option)
        extra_duration = datetime.now() - t - divide_duration - spread_getting_duration
        print("divide duration: ", divide_duration)
        print("spread getting: ", spread_getting_duration)
        print("extra duration: ", extra_duration)
        return combination_data
    
class DayTraderFSM:
    def __init__(self, trader_id):
        self.trader_id = trader_id
        self.state = 'IDLE'
        self.portfolio_value = 100000  # Starting with $100,000
        self.history = [('IDLE', 0, 100000)]  # Initial state with timestamp and portfolio value
        self.trade_count = 0  # Number of trades
        self.trade_types = []  # Types of trades
        self.time_in_state = {'IDLE': 0}

    def transition(self, event, timestamp):
        prev_state = self.state
        if self.state == 'IDLE':
            if event == 'TRADE':
                self.state = random.choice([
                    'VERTICAL', 'BUTTERFLY', 'DOUBLE_DIAGONAL', 'IRON_CONDOR', 'CALENDAR', 'STRADDLE', 'STRANGLE', 'IRON_BUTTERFLY', 'CONDOR', 'BOX', 'RATIO', 'SYNTHETIC_LONG', 'SYNTHETIC_SHORT'
                ])
        elif self.state in [
            'VERTICAL', 'BUTTERFLY', 'DOUBLE_DIAGONAL', 'IRON_CONDOR', 'CALENDAR', 'STRADDLE', 'STRANGLE', 'IRON_BUTTERFLY', 'CONDOR', 'BOX', 'RATIO', 'SYNTHETIC_LONG', 'SYNTHETIC_SHORT'
        ]:
            if event == 'TRADE':
                self.state = 'IDLE'

        if prev_state not in self.time_in_state:
            self.time_in_state[prev_state] = 0
        self.time_in_state[prev_state] += 1

        self.history.append((self.state, timestamp, self.portfolio_value))
        self.trade_count += 1
        self.trade_types.append(self.state)

    def trade(self, option_data, stock_data, timestamp):
        self.transition('TRADE', timestamp)
        trades = []
        if self.state == 'VERTICAL':
            trades = find_vertical_spreads(option_data)
        elif self.state == 'BUTTERFLY':
            trades = find_butterfly_spreads(option_data)
        elif self.state == 'DOUBLE_DIAGONAL':
            trades = find_double_diagonal_spreads(option_data)
        elif self.state == 'IRON_CONDOR':
            trades = find_iron_condor_spreads(option_data)
        elif self.state == 'CALENDAR':
            trades = find_calendar_spreads(option_data)
        elif self.state == 'STRADDLE':
            trades = find_straddle_spreads(option_data)
        elif self.state == 'STRANGLE':
            trades = find_strangle_spreads(option_data)
        elif self.state == 'IRON_BUTTERFLY':
            trades = find_iron_butterfly_spreads(option_data)
        elif self.state == 'CONDOR':
            trades = find_condor_spreads(option_data)
        elif self.state == 'BOX':
            trades = find_box_spreads(option_data)
        elif self.state == 'RATIO':
            trades = find_ratio_spreads(option_data)
        elif self.state == 'SYNTHETIC_LONG':
            trades = find_synthetic_long_stock(option_data)
        elif self.state == 'SYNTHETIC_SHORT':
            trades = find_synthetic_short_stock(option_data)

        # Preprocess and expand the data
        processed_trades = self.preprocess_trades(trades, stock_price)

        # Score the trades using advanced performance metrics
        scored_trades = self.score_trades(processed_trades, stock_price)
        return scored_trades

    def preprocess_trades(self, trades, stock_price):
        processed_trades = []
        for trade in trades:
            processed_trade = []
            for t in trade:
                processed_trade.append(self.preprocess_trade(t, stock_price))
            processed_trades.append(tuple(processed_trade))
        return processed_trades

    def preprocess_trade(self, trade, stock_price):
        trade['bid_ask_spread'] = trade['ask'] - trade['bid']
        trade['time_to_expiration'] = (pd.to_datetime(trade['expiration']) - pd.to_datetime(trade['quote_date'])).days
        trade['bid_ask_ratio'] = trade['bid'] / trade['ask'] if trade['ask'] != 0 else 0
        trade['delta_gamma_ratio'] = trade['delta'] / trade['gamma'] if trade['gamma'] != 0 else 0
        trade['z_score_volume'] = (trade['volume'] - trade['volume'].mean()) / trade['volume'].std()
        trade['z_score_open_interest'] = (trade['open_interest'] - trade['open_interest'].mean()) / trade['open_interest'].std()

        # Black-Scholes model for theoretical price and Greeks
        trade['bs_price'], trade['bs_delta'], trade['bs_gamma'], trade['bs_theta'], trade['bs_vega'] = self.black_scholes_model(
            stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])

        # Binomial model for theoretical price
        trade['binomial_price'] = self.binomial_option_pricing(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])

        # Monte Carlo model for theoretical price
        trade['mc_price'] = self.monte_carlo_simulation(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])

        # Additional models
        trade['black_scholes_merton_price'] = self.black_scholes_merton_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['heston_price'] = self.heston_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['bachelier_price'] = self.bachelier_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['barone_adesi_whaley_price'] = self.barone_adesi_whaley_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['geske_price'] = self.geske_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['whaley_price'] = self.whaley_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['trinomial_tree_price'] = self.trinomial_tree_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['finite_difference_price'] = self.finite_difference_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['local_volatility_price'] = self.local_volatility_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['jump_diffusion_price'] = self.jump_diffusion_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        trade['sabr_price'] = self.sabr_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])

        return trade

    def black_scholes_model(self, S, K, T, sigma, option_type, r=0.01):
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)

        if option_type == 'call':
            price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        elif option_type == 'put':
            price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

        delta = norm.cdf(d1) if option_type == 'call' else -norm.cdf(-d1)
        gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
        theta = - (S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) - r * K * np.exp(-r * T) * norm.cdf(d2)
        vega = S * norm.pdf(d1) * np.sqrt(T)

        return price, delta, gamma, theta, vega

    def binomial_option_pricing(self, S, K, T, sigma, option_type, r=0.01, steps=1000):
        dt = T / steps
        u = np.exp(sigma * np.sqrt(dt))
        d = 1 / u
        p = (np.exp(r * dt) - d) / (u - d)

        # Initialize the stock price tree
        stock_price_tree = np.zeros((steps + 1, steps + 1))
        stock_price_tree[:, 0] = S * (u ** np.arange(steps + 1)) * (d ** np.arange(steps + 1))[::-1]

        # Calculate option payoffs
        if option_type == 'call':
            payoffs = np.maximum(stock_price_tree[:, -1] - K, 0)
        elif option_type == 'put':
            payoffs = np.maximum(K - stock_price_tree[:, -1], 0)

        # Step backward through the tree
        for i in range(steps - 1, -1, -1):
            stock_price_tree[i, :] = np.exp(-r * dt) * (p * stock_price_tree[i + 1, :-1] + (1 - p) * stock_price_tree[i + 1, 1:])

        return stock_price_tree[0, 0]

    def monte_carlo_simulation(self, S, K, T, sigma, option_type, r=0.01, simulations=10000):
        dt = T / simulations
        S_T = S * np.exp((r - 0.5 * sigma ** 2) * T + sigma * np.sqrt(T) * np.random.normal(size=simulations))

        if option_type == 'call':
            payoffs = np.maximum(S_T - K, 0)
        elif option_type == 'put':
            payoffs = np.maximum(K - S_T, 0)

        return np.exp(-r * T) * np.mean(payoffs)

    def black_scholes_merton_model(self, S, K, T, sigma, option_type, r=0.01, q=0):
        d1 = (np.log(S / K) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)

        if option_type == 'call':
            price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        elif option_type == 'put':
            price = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)

        return price

    def heston_model(self, S, K, T, sigma, option_type, r=0.01, q=0, v0=0.1, kappa=1, theta=0.1, rho=-0.7, nu=0.3, num_simulations=10000):
        dt = T / num_simulations
        Z1 = np.random.normal(size=num_simulations)
        Z2 = np.random.normal(size=num_simulations)

        F_T = np.zeros(num_simulations)
        V_T = np.zeros(num_simulations)
        F_T[0] = S
        V_T[0] = v0

        for i in range(1, num_simulations):
            W1 = Z1[i] * np.sqrt(dt)
            W2 = rho * W1 + np.sqrt(1 - rho**2) * Z2[i] * np.sqrt(dt)
            V_T[i] = V_T[i - 1] + kappa * (theta - V_T[i - 1]) * dt + nu * np.sqrt(V_T[i - 1]) * W2
            V_T[i] = np.maximum(V_T[i], 0)  # Ensure volatility is non-negative
            F_T[i] = F_T[i - 1] * np.exp((r - q - 0.5 * V_T[i]) * dt + np.sqrt(V_T[i]) * W1)

        if option_type == 'call':
            payoffs = np.maximum(F_T - K, 0)
        elif option_type == 'put':
            payoffs = np.maximum(K - F_T, 0)

        V = np.exp(-r * T) * np.mean(payoffs)
        return V

    def bachelier_model(self, S, K, T, sigma, option_type):
        d = (S - K) / (sigma * np.sqrt(T))

        if option_type == 'call':
            price = (S - K) * norm.cdf(d) + sigma * np.sqrt(T) * norm.pdf(d)
        elif option_type == 'put':
            price = (K - S) * norm.cdf(-d) + sigma * np.sqrt(T) * norm.pdf(d)

        return price

    def barone_adesi_whaley_model(self, S, K, T, sigma, option_type, r=0.01, q=0, dividend=0, time_to_dividend=None):
        if time_to_dividend is None or time_to_dividend >= T:
            return self.black_scholes_merton_model(S, K, T, sigma, option_type, r, q)

        dt = T / 252
        n = int(T / dt)
        u = np.exp(sigma * np.sqrt(dt))
        d = 1 / u
        p = (np.exp((r - q) * dt) - d) / (u - d)

        S_tree = np.zeros((n + 1, n + 1))
        S_tree[0, 0] = S
        for i in range(1, n + 1):
            for j in range(i + 1):
                S_tree[j, i] = S_tree[j, i - 1] * u if j == 0 else S_tree[j - 1, i - 1] * d

        dividend_index = int(time_to_dividend / dt)
        S_tree[dividend_index:, :] *= (1 - dividend)

        V_tree = np.zeros((n + 1, n + 1))
        for i in range(n + 1):
            V_tree[i, n] = max(S_tree[i, n] - K, 0) if option_type == 'call' else max(K - S_tree[i, n], 0)

        for i in range(n - 1, -1, -1):
            for j in range(i + 1):
                V_tree[j, i] = np.exp(-r * dt) * (p * V_tree[j, i + 1] + (1 - p) * V_tree[j + 1, i + 1])
                if option_type == 'put' and S_tree[j, i] < K:
                    V_tree[j, i] = max(V_tree[j, i], K - S_tree[j, i])
                elif option_type == 'call' and S_tree[j, i] > K:
                    V_tree[j, i] = max(V_tree[j, i], S_tree[j, i] - K)

        return V_tree[0, 0]

    def geske_model(self, S, K, T, sigma, option_type, r=0.01, q=0, dividend=0, time_to_dividend=None):
        if time_to_dividend is None or time_to_dividend >= T:
            return self.black_scholes_merton_model(S, K, T, sigma, option_type, r, q)

        dt = T / 252
        n = int(T / dt)
        u = np.exp(sigma * np.sqrt(dt))
        d = 1 / u
        p = (np.exp((r - q) * dt) - d) / (u - d)

        S_tree = np.zeros((n + 1, n + 1))
        S_tree[0, 0] = S
        for i in range(1, n + 1):
            for j in range(i + 1):
                S_tree[j, i] = S_tree[j, i - 1] * u if j == 0 else S_tree[j - 1, i - 1] * d

        dividend_index = int(time_to_dividend / dt)
        S_tree[dividend_index:, :] *= (1 - dividend)

        V_tree = np.zeros((n + 1, n + 1))
        for i in range(n + 1):
            V_tree[i, n] = max(S_tree[i, n] - K, 0) if option_type == 'call' else max(K - S_tree[i, n], 0)

        for i in range(n - 1, -1, -1):
            for j in range(i + 1):
                V_tree[j, i] = np.exp(-r * dt) * (p * V_tree[j, i + 1] + (1 - p) * V_tree[j + 1, i + 1])
                if option_type == 'put' and S_tree[j, i] < K:
                    V_tree[j, i] = max(V_tree[j, i], K - S_tree[j, i])
                elif option_type == 'call' and S_tree[j, i] > K:
                    V_tree[j, i] = max(V_tree[j, i], S_tree[j, i] - K)

        return V_tree[0, 0]

    def whaley_model(self, S, K, T, sigma, option_type, r=0.01, q=0):
        dt = T / 252
        n = int(T / dt)
        u = np.exp((r - q - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt))
        d = np.exp((r - q - 0.5 * sigma**2) * dt - sigma * np.sqrt(dt))
        p = (np.exp((r - q) * dt) - d) / (u - d)

        S_tree = np.zeros((n + 1, n + 1))
        S_tree[0, 0] = S
        for i in range(1, n + 1):
            for j in range(i + 1):
                S_tree[j, i] = S_tree[j, i - 1] * u if j == 0 else S_tree[j - 1, i - 1] * d

        V_tree = np.zeros((n + 1, n + 1))
        for i in range(n + 1):
            V_tree[i, n] = max(S_tree[i, n] - K, 0) if option_type == 'call' else max(K - S_tree[i, n], 0)

        for i in range(n - 1, -1, -1):
            for j in range(i + 1):
                V_tree[j, i] = np.exp(-r * dt) * (p * V_tree[j, i + 1] + (1 - p) * V_tree[j + 1, i + 1])
                if option_type == 'put' and S_tree[j, i] < K:
                    V_tree[j, i] = max(V_tree[j, i], K - S_tree[j, i])
                elif option_type == 'call' and S_tree[j, i] > K:
                    V_tree[j, i] = max(V_tree[j, i], S_tree[j, i] - K)

        return V_tree[0, 0]

    def trinomial_tree_model(self, S, K, T, sigma, option_type, r=0.01, q=0, steps=1000):
        dt = T / steps
        u = np.exp(sigma * np.sqrt(dt))
        d = 1 / u
        m = np.sqrt(u * d)

        pu = (np.exp((r - q) * dt) - m) / (2 * (u - m))
        pm = 1 - pu - pd
        pd = (m - np.exp((r - q) * dt)) / (m - d)

        S_tree = np.zeros((steps + 1, steps + 1))
        S_tree[0, 0] = S
        for i in range(1, steps + 1):
            for j in range(i + 1):
                S_tree[j, i] = S_tree[j, i - 1] * u if j == 0 else S_tree[j - 1, i - 1] * m if j == i else S_tree[j - 1, i - 1] * d

        V_tree = np.zeros((steps + 1, steps + 1))
        for i in range(steps + 1):
            V_tree[i, steps] = max(S_tree[i, steps] - K, 0) if option_type == 'call' else max(K - S_tree[i, steps], 0)

        for i in range(steps - 1, -1, -1):
            for j in range(i + 1):
                V_tree[j, i] = np.exp(-r * dt) * (pu * V_tree[j, i + 1] + pm * V_tree[j + 1, i + 1] + pd * V_tree[j + 2, i + 1])
                if option_type == 'put' and S_tree[j, i] < K:
                    V_tree[j, i] = max(V_tree[j, i], K - S_tree[j, i])
                elif option_type == 'call' and S_tree[j, i] > K:
                    V_tree[j, i] = max(V_tree[j, i], S_tree[j, i] - K)

        return V_tree[0, 0]

    def finite_difference_model(self, S, K, T, sigma, option_type, r=0.01, q=0, steps=100, time_steps=100):
        dt = T / time_steps
        dx = (S * 4) / steps
        x_min = 0
        x_max = S * 4

        x = np.linspace(x_min, x_max, steps + 1)
        u = np.zeros((steps + 1, time_steps + 1))

        for i in range(steps + 1):
            u[i, time_steps] = max(x[i] - K, 0) if option_type == 'call' else max(K - x[i], 0)

        a = (r - q - sigma**2 / 2) * dt / dx
        b = 1 + sigma**2 * dt / dx**2
        c = (-r + q - sigma**2 / 2) * dt / dx

        for n in range(time_steps - 1, -1, -1):
            for i in range(1, steps):
                u[i, n] = a * u[i - 1, n + 1] + b * u[i, n + 1] + c * u[i + 1, n + 1]
            u[0, n] = max(u[0, n], K - x[0]) if option_type == 'put' else u[0, n]
            u[steps, n] = max(u[steps, n], x[steps] - K) if option_type == 'call' else u[steps, n]

        V = np.interp(S, x, u[:, 0])
        return V

    def local_volatility_model(self, S, K, T, sigma, option_type, r=0.01, q=0, steps=100, time_steps=100):
        dt = T / time_steps
        dx = (S * 4) / steps
        x_min = 0
        x_max = S * 4

        x = np.linspace(x_min, x_max, steps + 1)
        u = np.zeros((steps + 1, time_steps + 1))

        for i in range(steps + 1):
            u[i, time_steps] = max(x[i] - K, 0) if option_type == 'call' else max(K - x[i], 0)

        for n in range(time_steps - 1, -1, -1):
            t = n * dt
            for i in range(1, steps):
                sigma_i = sigma(x[i], t)
                a = (r - q - 0.5 * sigma_i**2) * dt / dx
                b = 1 + sigma_i**2 * dt / dx**2
                c = (-r + q - 0.5 * sigma_i**2) * dt / dx
                u[i, n] = a * u[i - 1, n + 1] + b * u[i, n + 1] + c * u[i + 1, n + 1]
            u[0, n] = max(u[0, n], K - x[0]) if option_type == 'put' else u[0, n]
            u[steps, n] = max(u[steps, n], x[steps] - K) if option_type == 'call' else u[steps, n]

        V = np.interp(S, x, u[:, 0])
        return V

    def jump_diffusion_model(self, S, K, T, sigma, option_type, r=0.01, q=0, lambda_jump=0.1, mu_jump=0, sigma_jump=0.3, num_simulations=10000):
        dt = T / num_simulations
        Z1 = np.random.normal(size=num_simulations)
        Z2 = np.random.normal(size=num_simulations)
        J = np.random.poisson(lambda_jump * dt, size=num_simulations)

        S_T = S * np.exp((r - q - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * Z1 + (mu_jump + sigma_jump * Z2) * J)

        if option_type == 'call':
            payoffs = np.maximum(S_T - K, 0)
        elif option_type == 'put':
            payoffs = np.maximum(K - S_T, 0)

        V = np.exp(-r * T) * np.mean(payoffs)
        return V

    def sabr_model(self, F, K, T, alpha, beta, rho, nu, r=0.01, num_simulations=10000):
        dt = T / num_simulations
        Z1 = np.random.normal(size=num_simulations)
        Z2 = np.random.normal(size=num_simulations)

        F_T = np.zeros(num_simulations)
        alpha_T = np.zeros(num_simulations)
        F_T[0] = F
        alpha_T[0] = alpha

        for i in range(1, num_simulations):
            W1 = Z1[i] * np.sqrt(dt)
            W2 = rho * W1 + np.sqrt(1 - rho**2) * Z2[i] * np.sqrt(dt)
            alpha_T[i] = alpha_T[i - 1] * np.exp((nu - 0.5 * nu**2) * dt + nu * W2)
            alpha_T[i] = np.maximum(alpha_T[i], 0)  # Ensure volatility is non-negative
            F_T[i] = F_T[i - 1] * np.exp((r - 0.5 * alpha_T[i]**2) * dt + alpha_T[i] * W1)

        payoffs = np.maximum(F_T - K, 0)
        V = np.exp(-r * T) * np.mean(payoffs)
        return V

    def score_trades(self, trades, stock_price):
        scored_trades = []
        for trade in trades:
            score = self.calculate_score(trade, stock_price)
            scored_trades.append((*trade, score))
        return scored_trades

    def calculate_score(self, trade, stock_price):
        # Define weights for each variable
        weights = {
            'bid': 0.05, 'ask': 0.05, 'volume': 0.1, 'open_interest': 0.1,
            'delta': 0.1, 'gamma': 0.05, 'theta': 0.05, 'vega': 0.05, 'implied_volatility': 0.05,
            'bid_ask_spread': 0.05, 'time_to_expiration': 0.05, 'bid_ask_ratio': 0.05, 'delta_gamma_ratio': 0.05,
            'z_score_volume': 0.05, 'z_score_open_interest': 0.05, 'bs_price': 0.05, 'binomial_price': 0.05,
            'mc_price': 0.05, 'black_scholes_merton_price': 0.05, 'heston_price': 0.05, 'bachelier_price': 0.05,
            'barone_adesi_whaley_price': 0.05, 'geske_price': 0.05, 'whaley_price': 0.05, 'trinomial_tree_price': 0.05,
            'finite_difference_price': 0.05, 'local_volatility_price': 0.05, 'jump_diffusion_price': 0.05,
            'sabr_price': 0.05
        }

        # Extract metrics from the trade
        metrics = {
            'bid': np.mean([t['bid'] for t in trade]),
            'ask': np.mean([t['ask'] for t in trade]),
            'volume': np.mean([t['volume'] for t in trade]),
            'open_interest': np.mean([t['open_interest'] for t in trade]),
            'delta': np.mean([t['delta'] for t in trade]),
            'gamma': np.mean([t['gamma'] for t in trade]),
            'theta': np.mean([t['theta'] for t in trade]),
            'vega': np.mean([t['vega'] for t in trade]),
            'implied_volatility': np.mean([t['implied_volatility'] for t in trade]),
            'bid_ask_spread': np.mean([t['bid_ask_spread'] for t in trade]),
            'time_to_expiration': np.mean([t['time_to_expiration'] for t in trade]),
            'bid_ask_ratio': np.mean([t['bid_ask_ratio'] for t in trade]),
            'delta_gamma_ratio': np.mean([t['delta_gamma_ratio'] for t in trade]),
            'z_score_volume': np.mean([t['z_score_volume'] for t in trade]),
            'z_score_open_interest': np.mean([t['z_score_open_interest'] for t in trade]),
            'bs_price': np.mean([t['bs_price'] for t in trade]),
            'binomial_price': np.mean([t['binomial_price'] for t in trade]),
            'mc_price': np.mean([t['mc_price'] for t in trade]),
            'black_scholes_merton_price': np.mean([t['black_scholes_merton_price'] for t in trade]),
            'heston_price': np.mean([t['heston_price'] for t in trade]),
            'bachelier_price': np.mean([t['bachelier_price'] for t in trade]),
            'barone_adesi_whaley_price': np.mean([t['barone_adesi_whaley_price'] for t in trade]),
            'geske_price': np.mean([t['geske_price'] for t in trade]),
            'whaley_price': np.mean([t['whaley_price'] for t in trade]),
            'trinomial_tree_price': np.mean([t['trinomial_tree_price'] for t in trade]),
            'finite_difference_price': np.mean([t['finite_difference_price'] for t in trade]),
            'local_volatility_price': np.mean([t['local_volatility_price'] for t in trade]),
            'jump_diffusion_price': np.mean([t['jump_diffusion_price'] for t in trade]),
            'sabr_price': np.mean([t['sabr_price'] for t in trade]),
        }

        # Normalize metrics
        scaler = MinMaxScaler()
        normalized_metrics = {k: scaler.fit_transform(np.array(v).reshape(-1, 1)).flatten()[0] for k, v in metrics.items()}

        # Calculate weighted score for each variable
        score = sum(weights[k] * normalized_metrics[k] for k in weights.keys())
        return score


## Finding functions as defined previously

def find_vertical_spreads(option_data):
    vertical_spreads = []
    for i in range(len(option_data)):
        for j in range(i + 1, len(option_data)):
            if option_data.iloc[i]['type'] == option_data.iloc[j]['type'] and option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']:
                vertical_spreads.append((option_data.iloc[i], option_data.iloc[j]))
    return vertical_spreads

def find_butterfly_spreads(option_data):
    butterfly_spreads = []
    for i in range(len(option_data)):
        for j in range(i + 1, len(option_data)):
            middle_strike = (option_data.iloc[i]['strike'] + option_data.iloc[j]['strike']) / 2
            middle_option = option_data[(option_data['strike'] == middle_strike) & (option_data['expiration'] == option_data.iloc[i]['expiration'])]
            if not middle_option.empty:
                butterfly_spreads.append((option_data.iloc[i], middle_option.iloc[0], option_data.iloc[j]))
    return butterfly_spreads

def find_double_diagonal_spreads(option_data):
    double_diagonal_spreads = []
    for i in range(len(option_data)):
        for j in range(i + 1, len(option_data)):
            for k in range(len(option_data)):
                for l in range(k + 1, len(option_data)):
                    if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] == option_data.iloc[k]['type'] == option_data.iloc[l]['type'] and
                            option_data.iloc[i]['expiration'] < option_data.iloc[j]['expiration'] and
                            option_data.iloc[k]['expiration'] < option_data.iloc[l]['expiration']):
                        double_diagonal_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k], option_data.iloc[l]))
    return double_diagonal_spreads

def find_iron_condor_spreads(option_data):
    iron_condor_spreads = []
    for i in range(len(option_data)):
        for j in range(i + 1, len(option_data)):
            for k in range(len(option_data)):
                for l in range(k + 1, len(option_data)):
                    if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] == option_data.iloc[k]['type'] == option_data.iloc[l]['type'] and
                            option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration'] == option_data.iloc[l]['expiration']):
                        iron_condor_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k], option_data.iloc[l]))
    return iron_condor_spreads

def find_calendar_spreads(option_data):
    calendar_spreads = []
    for i in range(len(option_data)):
        for j in range(i + 1, len(option_data)):
            if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] and option_data.iloc[i]['strike'] == option_data.iloc[j]['strike']):
                calendar_spreads.append((option_data.iloc[i], option_data.iloc[j]))
    return calendar_spreads

def find_straddle_spreads(option_data):
    straddle_spreads = []
    for i in range(len(option_data)):
        for j in range(len(option_data)):
            if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                    option_data.iloc[i]['strike'] == option_data.iloc[j]['strike'] and
                    option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                straddle_spreads.append((option_data.iloc[i], option_data.iloc[j]))
    return straddle_spreads

def find_strangle_spreads(option_data):
    strangle_spreads = []
    for i in range(len(option_data)):
        for j in range(len(option_data)):
            if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                    option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                strangle_spreads.append((option_data.iloc[i], option_data.iloc[j]))
    return strangle_spreads

def find_iron_butterfly_spreads(option_data):
    iron_butterfly_spreads = []
    for i in range(len(option_data)):
        for j in range(i + 1, len(option_data)):
            for k in range(len(option_data)):
                for l in range(k + 1, len(option_data)):
                    if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                            option_data.iloc[k]['type'] == 'call' and option_data.iloc[l]['type'] == 'put' and
                            option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration'] == option_data.iloc[l]['expiration']):
                        iron_butterfly_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k], option_data.iloc[l]))
    return iron_butterfly_spreads

def find_condor_spreads(option_data):
    condor_spreads = []
    for i in range(len(option_data)):
        for j in range(i + 1, len(option_data)):
            for k in range(len(option_data)):
                for l in range(k + 1, len(option_data)):
                    if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] == option_data.iloc[k]['type'] == option_data.iloc[l]['type'] and
                            option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration'] == option_data.iloc[l]['expiration']):
                        condor_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k], option_data.iloc[l]))
    return condor_spreads

def find_box_spreads(option_data):
    box_spreads = []
    for i in range(len(option_data)):
        for j in range(len(option_data)):
            for k in range(len(option_data)):
                for l in range(len(option_data)):
                    if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'call' and
                            option_data.iloc[k]['type'] == 'put' and option_data.iloc[l]['type'] == 'put' and
                            option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration'] == option_data.iloc[l]['expiration']):
                        box_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k], option_data.iloc[l]))
    return box_spreads

def find_ratio_spreads(option_data):
    ratio_spreads = []
    for i in range(len(option_data)):
        for j in range(len(option_data)):
            for k in range(len(option_data)):
                if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] == option_data.iloc[k]['type'] and
                        option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration']):
                    ratio_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k]))
    return ratio_spreads

def find_synthetic_long_stock(option_data):
    synthetic_long_stocks = []
    for i in range(len(option_data)):
        for j in range(len(option_data)):
            if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                    option_data.iloc[i]['strike'] == option_data.iloc[j]['strike'] and
                    option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                synthetic_long_stocks.append((option_data.iloc[i], option_data.iloc[j]))
    return synthetic_long_stocks

def find_synthetic_short_stock(option_data):
    synthetic_short_stocks = []
    for i in range(len(option_data)):
        for j in range(len(option_data)):
            if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                    option_data.iloc[i]['strike'] == option_data.iloc[j]['strike'] and
                    option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                synthetic_short_stocks.append((option_data.iloc[i], option_data.iloc[j]))
    return synthetic_short_stocks
