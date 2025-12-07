from ta import add_all_ta_features
import pandas as pd
import numpy as np
from dotenv import load_dotenv
from ..util import filekey_getter

load_dotenv(dotenv_path="prediction/.env")

basic_max_cash = 1000

# Define FSM States
class TraderState:
    HOLD = 0
    BUY = 1
    SELL = 2

# Define the Trader FSM
class TraderFSM:
    def __init__(self, initial_state=TraderState.HOLD, num_traders = 1000, sim_days = 14):
        self.state = initial_state
        self.holdings = 0
        self.cash = []
        self.num_traders = num_traders
        self.sim_days = sim_days
        self.past_db = {}
        self.trader_id = 0
    
    # feature engineering using technical indicators
    def preprocess_data(self, data):
        data_with_features = add_all_ta_features(
            df=data, 
            open='open', 
            high='high', 
            low='low', 
            close='close', 
            volume='volume', 
            fillna=True,
            vectorized=True
        )

        return data_with_features

    def db_initializer(self, s3_client, storage_option):
        volume_data = pd.DataFrame(np.random.rand(self.num_traders, self.sim_days) * basic_max_cash)
        file_keys = filekey_getter(s3_client, ['stocks'], limit=self.sim_days)['stocks']
        
        past_df = {}
        for trader_id in range(self.num_traders):
            past_df.update({trader_id: []})

        for key in file_keys:
            print(key)
            df = pd.read_csv(f"s3://stockproj/" + key,
                             storage_options=storage_option)
            df = df.drop(['symbol', 'adjust_close', 'volume'], axis=1)

            for trader_id in range(self.num_traders):
                past_df[trader_id].append(pd.DataFrame(df.iloc[trader_id]).T)

        for trader_id in range(self.num_traders):
            past_df[trader_id] = pd.concat(past_df[trader_id])

        # past_df = pd.concat(past_df)

        self.past_db = {}        
        for trader_id in range(self.num_traders):
            past_df[trader_id].insert(4, 'volume', list(volume_data.iloc[trader_id]), True)
            self.past_db.update({trader_id: past_df[trader_id]})
            past_df[trader_id] = past_df[trader_id].drop(['volume'], axis=1)

        for trader_id in self.past_db:
            self.past_db[trader_id] = self.preprocess_data(self.past_db[trader_id])

        # for trader_id in self.past_db:
        #     self.past_db[trader_id].to_csv(f"feature_engineered_past_db/{trader_id}.csv")

        self.cash = []
        for i in range(self.num_traders):
            self.cash.append(self.past_db[i].iloc[-1]['volume'])

    def should_buy(self, market_data):
        # print("rsi val: ", market_data['momentum_rsi'])
        # Implement buying logic (e.g., if RSI < 30)
        return market_data['momentum_rsi'] < 30

    def should_sell(self, market_data):
        # Implement selling logic (e.g., if RSI > 70)
        return market_data['momentum_rsi'] > 70

    def should_hold(self, market_data):
        # Implement holding logic (e.g., if 30 <= RSI <= 70)
        return 30 <= market_data['momentum_rsi'] <= 70
    
    def transition(self, market_data):

        current_price = market_data['close']
        if self.state == TraderState.HOLD:
            if self.should_buy(market_data):
                print(f"trader {self.trader_id} should buy")
                self.state = TraderState.BUY
                
                self.holdings = self.cash[self.trader_id] / current_price
                self.cash[self.trader_id] = 0
        elif self.state == TraderState.BUY:
            if self.should_sell(market_data):
                print(f"trader {self.trader_id} should sell")
                self.state = TraderState.SELL
                self.cash[self.trader_id] = self.holdings * current_price
                self.holdings = 0
        elif self.state == TraderState.SELL:
            if self.should_hold(market_data):
                print(f"trader {self.trader_id} should hold")
                self.state = TraderState.HOLD

    def get_portfolio_value(self, current_price):
        return self.cash[self.trader_id] + self.holdings * current_price

    def simulate_trader(self):
        PORTFOLIO_Vals = {}

        for trader_id in range(self.num_traders):
            self.trader_id = trader_id
            portfolio_values = []
            for day in range(self.sim_days):
                daily_data = self.past_db[trader_id].iloc[day]
                self.transition(daily_data)
                current_price = daily_data['close']
                portfolio_values.append(self.get_portfolio_value(current_price))

            PORTFOLIO_Vals.update({trader_id: portfolio_values})

        # print("pval: ", PORTFOLIO_Vals)

        return PORTFOLIO_Vals
