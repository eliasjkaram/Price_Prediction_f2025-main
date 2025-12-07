import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
from multiprocessing import Process, Manager
from dotenv import load_dotenv
import json
from prediction.Config.vars import SPREAD_LIST, SCORER_DICT, SIM_HEADER_LIST
from .spread.spread import Divider, Combination_scorer
from scipy.stats import norm
import random
from sklearn.preprocessing import MinMaxScaler
import boto3
from dotenv import load_dotenv
import shutil
from ..util import filekey_getter

load_dotenv(dotenv_path="prediction/.env")

AWS_ACCESS_KEY = os.environ.get("AWS_ACCESS_KEY")
AWS_SECRET_ACCESS_KEY = os.environ.get("SECRET_ACCESS_KEY")

# Storage options for AWS
storage_option = {
                    "key": AWS_ACCESS_KEY,
                    "secret": AWS_SECRET_ACCESS_KEY
                }

# Initialize Divider and Combination_Scorer
divider = Divider()
scorer = Combination_scorer()

batch_client = boto3.client(
    "batch",
    region_name='us-east-2',
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY
)

s3_client = boto3.client(
    "s3",
    region_name='us-east-2',
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY
)

bucket_name = 'stockproj'

def fname_generator():
    contents = []
    response = s3_client.list_objects_v2(Bucket = bucket_name, Prefix = 'spreadresults')
    print(response)
    contents.extend(response['Contents'])
    while len(response['Contents']) == 1000:
        token = response['NextContinuationToken']
        response = s3_client.list_objects_v2(Bucket = bucket_name, Prefix = 'spreadresults', ContinuationToken=token)
        contents.extend(response-['Contents'])

    keys = [content['Key'] for content in contents]
    folder_names = set()
    for key in keys:
        if key.split("/")[0] == 'spreadresults':
            folder_names.add(key.split("/")[1])
    folder_names.remove('')

    return len(folder_names)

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
        # option_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\options.csv")
        # stock_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\stocks.csv")
        option_data = option_data[option_data['volume'] != 0]

        # GET DIVIDEN PART
        print("Dividing . . .")
        t = datetime.now()
        num_batchs = 100

        match spread_type:
            case 'Vertical':
                dividen_part = divider.divider_two(option_data, num_batchs)
            case 'Butterfly':
                dividen_part = divider.butterfly_divide(option_data, num_batchs)
            case 'Double Diagonal':
                dividen_part = divider.doublediagonal_divide(option_data, num_batchs)
            case 'Diagonal':
                dividen_part = divider.divider_two(option_data, num_batchs)

        print("dividen_part sample: ", dividen_part[0], dividen_part[1])
        divide_duration = datetime.now() - t
        # GET SPREAD
        print("getting spreads . . .")
        fname = fname_generator()
        s3_client.put_object(Body = json.dumps({'key': f'init_upload for {fname}th folder'}), Bucket = bucket_name, Key=f'spreadresults/{fname}/init.json')
        job_IDs = []
        for i in range(num_batchs):
            response = batch_client.submit_job(
                    jobName = "b-objdetector-j",
                    jobDefinition = f"arn:aws:batch:us-east-2:891377212252:job-definition/spread_fargate_jd_v1:1",
                    jobQueue = "arn:aws:batch:us-east-2:891377212252:job-queue/spread_fargate_jq_v1",
                    dependsOn = [],
                    arrayProperties = {},
                    # retryStrategy = {},
                    # timeout = {},
                    parameters = {},
                    containerOverrides = {
                        "resourceRequirements": [],
                        "environment": [
                        {
                            "name": "START",
                            "value": f"{dividen_part[i]}"
                        },
                        {
                            "name": "END",
                            "value": f"{dividen_part[i + 1]}"
                        },
                        {
                            "name": "DB_SELECTION",
                            "value": f"{db_selection}"
                        },
                        {
                            "name": "SPREAD_TYPE",
                            "value": f"{spread_type}"
                        },
                        {
                            "name": "FNAME",
                            "value": f"{fname}"
                        },
                        {
                            "name": "FILENAME",
                            "value": f"{i}"
                        }
                        ]
                    }
                )
            job_IDs.append(response['jobId'])
            print("Submitted Job: ", response['jobId'])

        n = 0
        t = datetime.now()
        while n < num_batchs:
            response = batch_client.describe_jobs(jobs = job_IDs)
            job_statuses = [job['status'] for job in response['jobs']]
            print(job_statuses)
            # Check the job status
            n = 0
            s = 0
            for i, job_status in enumerate(job_statuses):
                if job_status in ['SUCCEEDED', 'FAILED']:
                    print(f'Job {i} has {job_status}')
                    n += 1
                    if job_status == 'SUCCEEDED':
                        s += 1
            
            print(f'{n} jobs are completed. Waiting for completion of all jobs...')
            time.sleep(10)
        print("job state: ", response)
        if s == num_batchs:
        # if True:
            try:
                shutil.rmtree('spread_res')
            except:
                pass
    
            if not os.path.isdir('spread_res'): os.mkdir('spread_res')
            folder_name = fname_generator()
            if folder_name != 0:
                objs = s3_client.list_objects_v2(Bucket = bucket_name, Prefix = f'spreadresults/{fname}')['Contents']
                for i, obj in enumerate(objs):
                    key = obj['Key']
                    downloaded_file = f"spread_res/{i}.json"
                    s3_client.download_file(bucket_name, key, downloaded_file)
                    print("downloaded ", downloaded_file)
            # manager = Manager()
            # combination_list = manager.list()

            # threads = []
            # for i in range(num_threads):
            #     thread = Process(target=getattr(self, SPREAD_GETTER_DICT[spread_type]), args=(combination_list, option_data, stock_data, dividen_part[i], dividen_part[i + 1]))
            #     thread.start()
            #     threads.append(thread)
            
            # for thread in threads:
            #     thread.join()
            # spread_getting_duration = datetime.now() - t - divide_duration
            # combination_list = list(combination_list)
            # combination_list.sort(key=lambda x: x[0][10], reverse=True)
            combination_list = []
            for file_name in os.listdir('spread_res'):
                with open('spread_res/' + file_name, 'r') as f:
                    print(file_name)
                    lis = json.load(f)
                    combination_list.extend(lis)

            cleaned_list = []
            for lis in combination_list:
                try:
                    sh = len(lis[1])
                except:
                    sh = 1
                if sh:
                    cleaned_list.append(lis[1][0])
            for lis in cleaned_list:
                if type(lis) == str:
                    cleaned_list.remove(lis)

            cleaned_list.sort(key=lambda x: x[0][10], reverse=True)
            new_list = []
            for combination in cleaned_list:
                new_list.extend(combination)

            # # Build response dataframe
            # print("Formatting response DataFrame . . .")
            column_names = ['Spread', 'Side', 'Qty', 'Symbol', 'Exp', 'Strike', 'Type', 'Mark', 'Prob Of Profit', 'Max Profit', 'PL/Margin', 'Front Vol', 'Back Vol', 'Vol Diff', 'Delta']
            combination_data = pd.DataFrame(new_list, columns=column_names)
            # extra_duration = datetime.now() - t - divide_duration - spread_getting_duration
            # print("divide duration: ", divide_duration)
            # print("spread getting: ", spread_getting_duration)
            # print("extra duration: ", extra_duration)
            return combination_data
        else:
            return 'failed'
    
class DayTraderFSM:
    def __init__(self, sim_date):
        # self.trader_id = trader_id

        self.sim_date = sim_date
        self.portfolio_value = 100000  # Starting with $100,000
        self.history = [('IDLE', 0, 100000)]  # Initial state with timestamp and portfolio value
        self.spread_types = ['Vertical']#, 'Butterfly', 'Double Diagonal', 'Iron Condor', 'Calendar', 'Straddle', 'Strangle', 'Iron Butterfly', 'Condor', 'Box', 'Ratio', 'Synthetic Long', 'Synthetic Short']
        self.num_threads = 8
        # self.trade_count = 0  # Number of trades
        # self.trade_types = []  # Types of trades
        # self.time_in_state = {'IDLE': 0}

    def transition(self, event, timestamp):
        prev_state = self.state
        if self.state == 'IDLE':
            if event == 'TRADE':
                self.state = 'Vertical'
                # self.state = random.choice(SPREAD_LIST)
        elif self.state in SPREAD_LIST:
            if event == 'TRADE':
                self.state = 'IDLE'

        if prev_state not in self.time_in_state:
            self.time_in_state[prev_state] = 0
        self.time_in_state[prev_state] += 1

        self.history.append((self.state, timestamp, self.portfolio_value))
        self.trade_count += 1
        self.trade_types.append(self.state)

    def trade(self):
        def state_getter():
            keys = filekey_getter(s3_client, ['options'], 0)['options']
            titles = [key.split("/")[-1][:10] for key in keys]

            if self.sim_date in titles:
                state = 'TRADE'
            else:
                state = 'IDLE'
            
            return state
        
        state = state_getter()

        scored_trades = []
        if state == 'IDLE':
            return []
        else:
            option_data = pd.read_csv(f"s3://stockproj/stockdb/options/{self.sim_date}options.csv",
                          storage_options=storage_option)
            stock_data = pd.read_csv(f"s3://stockproj/stockdb/stocks/{self.sim_date}stocks.csv",
                                    storage_options=storage_option)
            # option_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\\options.csv")
            # stock_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\\stocks.csv")
            
            for spread in self.spread_types:
                match spread:
                    case 'Vertical':
                        dividen_part = divider.divider_two(option_data, self.num_threads)
                    case 'Butterfly':
                        dividen_part = divider.butterfly_divide(option_data, self.num_threads)
                    case 'Double Diagonal':
                        dividen_part = divider.doublediagonal_divide(option_data, self.num_threads)
                    case 'Diagonal':
                        dividen_part = divider.divider_two(option_data, self.num_threads)

                manager = Manager()
                combination_list = manager.list()

                threads = []
                for i in range(self.num_threads):
                    match spread:
                        case 'Vertical':
                            thread = Process(target=self.scorer_verticalspread, args=(combination_list, option_data, stock_data, dividen_part[i], dividen_part[i + 1]))
                            # scored_trades.extend(self.scorer_verticalspread(option_data, stock_data))
                        case 'Butterfly':
                            thread = Process(target=self.scorer_butterflyspread, args=(combination_list, option_data, stock_data, dividen_part[i], dividen_part[i + 1]))
                    
                    thread.start()
                    threads.append(thread)
                
                for thread in threads:
                    thread.join()

                combination_list = list(combination_list)
                combination_arr = np.array(combination_list)
                df = pd.DataFrame({key: combination_arr[:, i] for i, key in enumerate(SIM_HEADER_LIST)}, columns=SIM_HEADER_LIST)
                
                df.to_csv(f"s3://stockproj/simulateresults/{self.sim_date}_{spread}",
                                index=False,
                                storage_options=storage_option)
                
                return combination_list
            # return scored_trades
        # stock_price = stock_data['open']
        # print("initializing transition . . .")
        # self.transition('TRADE', timestamp)

        # print("Getting spread . . .")
        # print("spread type: ", self.state)
        # trades = []

        # # Preprocess and expand the data
        # print("Predicting Prices . . .")
        # processed_trades = self.preprocess_trades(trades, stock_price)

        # # Score the trades using advanced performance metrics
        # print("getting Score . . .")
        # scored_trades = self.score_trades(processed_trades, stock_price)

    def scorer_verticalspread(self, combination_list: list, option_data: pd.DataFrame, stock_data: pd.DataFrame, start, end):
        count = 0
        cur = -1
        for ii, (asset, asset_group) in enumerate(option_data.groupby('underlying')):
            cur += 1
            if cur < start:
                continue
            if cur >= end:
                break

            for jj, (expire, expire_group) in enumerate(asset_group.groupby('expiration')):
                for kk, (option_type, type_group) in enumerate(expire_group.groupby('type')):
                    type_group = type_group.reset_index(drop=True)
                    length = len(type_group)
                    print(ii, " : ", jj, " : ", kk)
                    print("len: ", length)
                    for i in range(length):
                        for j in range(i + 1, length):
                            print(i, j)
                            stock_price = stock_data[stock_data['symbol'] == asset]['open']
                            preprocess_trades = self.preprocess_trades((type_group.iloc[i], type_group.iloc[j]), stock_price)
                            score = self.score_trades(preprocess_trades, stock_price)

                            combination_list.append(['VERTICAL', score].extend(list(type_group.iloc[i])))
                            combination_list.append(['', ''].extend(list(type_group.iloc[j])))

    def scorer_butterflyspread(self, combination_list: list, option_data: pd.DataFrame, stock_data: pd.DataFrame, start, end):
        count = 0
        cur = -1
        for symbol, symbol_group in option_data.groupby('underlying'):
            cur += 1
            if cur < start:
                continue
            if cur >= end:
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
                                preprocess_trades = self.preprocess_trades((type_group.iloc[i], type_group.iloc[j]), stock_price)
                                score = self.score_trades(preprocess_trades, stock_price)

                                combination_list.append(['BUTTERFLY', score].extend(list(type_group.iloc[i])))
                                combination_list.append(['', ''].extend(list(type_group.iloc[j])))
                        
    def preprocess_trades(self, trades, stock_price):
        processed_trade = []
        for t in trades:
            processed_trade.append(self.preprocess_trade(t, stock_price))

        return processed_trade

    def preprocess_trade(self, trade, stock_price):
        trade_dic = dict(trade)

        trade_dic['bid_ask_spread'] = trade['ask'] - trade['bid']
        trade_dic['time_to_expiration'] = (pd.to_datetime(trade['expiration']) - pd.to_datetime(trade['quote_date'])).days
        trade_dic['bid_ask_ratio'] = trade['bid'] / trade['ask'] if trade['ask'] != 0 else 0
        trade_dic['delta_gamma_ratio'] = trade['delta'] / trade['gamma'] if trade['gamma'] != 0 else 0

        std_volume = trade['implied_volatility'] * np.sqrt(trade_dic['time_to_expiration'] / 365)
        trade_dic['z_score_volume'] = (trade['volume'] - trade['volume'].mean()) / std_volume
        # trade['z_score_open_interest'] = (trade['open_interest'] - trade['open_interest'].mean()) / trade['open_interest'].std()

        # print("Applying Calculators . . .")
        # # Black-Scholes model for theoretical price and Greeks
        # print("\t--->\tBlack-Scholes")
        # trade['bs_price'], trade['bs_delta'], trade['bs_gamma'], trade['bs_theta'], trade['bs_vega'] = self.black_scholes_model(
        #     stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])

        # Binomial model for theoretical price
        # print("\t--->\tbinomial")
        # trade['binomial_price']                 = self.binomial_option_pricing(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tmc")
        # trade['mc_price']                       = self.monte_carlo_simulation(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tblack_scholes_merton")
        trade_dic['black_scholes_merton_price']     = self.black_scholes_merton_model(stock_price, trade['strike'], trade_dic['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\theston")
        # trade['heston_price']                   = self.heston_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tbachelier")
        trade_dic['bachelier_price']                = self.bachelier_model(stock_price, trade['strike'], trade_dic['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tbarone_adesi_whaley")
        trade_dic['barone_adesi_whaley_price']      = self.barone_adesi_whaley_model(stock_price, trade['strike'], trade_dic['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tgeske")
        trade_dic['geske_price']                    = self.geske_model(stock_price, trade['strike'], trade_dic['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\twhaley")
        # trade['whaley_price']                   = self.whaley_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\ttrinomial_tree")
        # trade['trinomial_tree_price']           = self.trinomial_tree_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tfinite_difference")
        # trade['finite_difference_price']        = self.finite_difference_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tlocal_volatility")
        # trade['local_volatility_price']         = self.local_volatility_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tjump_diffusion")
        # trade['jump_diffusion_price']           = self.jump_diffusion_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])
        # print("\t--->\tsabr")
        # trade['sabr_price']                     = self.sabr_model(stock_price, trade['strike'], trade['time_to_expiration'], trade['implied_volatility'], trade['type'])

        return trade_dic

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
        temp = S * (u ** np.arange(steps + 1)) * (d ** np.arange(steps + 1))[::-1]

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
        score = self.calculate_score(trades, stock_price)
        scored_trades.append((*trades, score))
        return scored_trades

    def calculate_score(self, trades, stock_price):
        # Define weights for each variable
        # weights = {
        #     'bid': 0.05, 'ask': 0.05, 'volume': 0.1, 'open_interest': 0.1,
        #     'delta': 0.1, 'gamma': 0.05, 'theta': 0.05, 'vega': 0.05, 'implied_volatility': 0.05,
        #     'bid_ask_spread': 0.05, 'time_to_expiration': 0.05, 'bid_ask_ratio': 0.05, 'delta_gamma_ratio': 0.05,
        #     'z_score_volume': 0.05, 'z_score_open_interest': 0.05, 'bs_price': 0.05, 'binomial_price': 0.05,
        #     'mc_price': 0.05, 'black_scholes_merton_price': 0.05, 'heston_price': 0.05, 'bachelier_price': 0.05,
        #     'barone_adesi_whaley_price': 0.05, 'geske_price': 0.05, 'whaley_price': 0.05, 'trinomial_tree_price': 0.05,
        #     'finite_difference_price': 0.05, 'local_volatility_price': 0.05, 'jump_diffusion_price': 0.05,
        #     'sabr_price': 0.05
        # }
        weights = {
            'bid': 0.05, 'ask': 0.05, 'volume': 0.1, 'open_interest': 0.1,
            'delta': 0.1, 'gamma': 0.05, 'theta': 0.05, 'vega': 0.05, 'implied_volatility': 0.05,
            'bid_ask_spread': 0.05, 'time_to_expiration': 0.05, 'bid_ask_ratio': 0.05, 'delta_gamma_ratio': 0.05,
            'z_score_volume': 0.05, 'black_scholes_merton_price': 0.05, 'bachelier_price': 0.05,
            'barone_adesi_whaley_price': 0.05, 'geske_price': 0.05
        }

        # Extract metrics from the trade
        metrics = {
            'bid': np.mean([t['bid'] for t in trades]),
            'ask': np.mean([t['ask'] for t in trades]),
            'volume': np.mean([t['volume'] for t in trades]),
            'open_interest': np.mean([t['open_interest'] for t in trades]),
            'delta': np.mean([t['delta'] for t in trades]),
            'gamma': np.mean([t['gamma'] for t in trades]),
            'theta': np.mean([t['theta'] for t in trades]),
            'vega': np.mean([t['vega'] for t in trades]),
            'implied_volatility': np.mean([t['implied_volatility'] for t in trades]),
            'bid_ask_spread': np.mean([t['bid_ask_spread'] for t in trades]),
            'time_to_expiration': np.mean([t['time_to_expiration'] for t in trades]),
            'bid_ask_ratio': np.mean([t['bid_ask_ratio'] for t in trades]),
            'delta_gamma_ratio': np.mean([t['delta_gamma_ratio'] for t in trades]),
            'z_score_volume': np.mean([t['z_score_volume'] for t in trades]),
            'black_scholes_merton_price': np.mean([t['black_scholes_merton_price'] for t in trades]),
            'bachelier_price': np.mean([t['bachelier_price'] for t in trades]),
            'barone_adesi_whaley_price': np.mean([t['barone_adesi_whaley_price'] for t in trades]),
            'geske_price': np.mean([t['geske_price'] for t in trades]),
        }

        # Normalize metrics
        scaler = MinMaxScaler()
        normalized_metrics = {k: scaler.fit_transform(np.array(v).reshape(-1, 1)).flatten()[0] for k, v in metrics.items()}

        # Calculate weighted score for each variable
        score = sum(weights[k] * normalized_metrics[k] for k in weights.keys())
        return score
