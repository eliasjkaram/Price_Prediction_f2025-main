import os
import pandas as pd
import numpy as np
from datetime import datetime
from scipy.stats import norm
from prediction.Funcs.optiondb_divider import *
from .scorer import *
from multiprocessing import Process, Manager
from dotenv import load_dotenv

load_dotenv("prediction/.env")

storage_option = {
                    "key": os.getenv('AWS_ACCESS_KEY'),
                    "secret": os.getenv('SECRET_ACCESS_KEY')
                }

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
                            t = vertical_combination_score(stock_price, type_group.iloc[i], type_group.iloc[j])
                            if len(t) > 0:
                                combination_first = ['VERTICAL', 'SELL', -1, symbol, type_group.iloc[i]['expiration'], type_group.iloc[i]['strike'], type_group.iloc[i]['type'], t[4], f'{t[0]}%', f'{t[1]}%', t[1], f'{t[2]}%', f'{t[3]}%', f'{abs(t[3] - t[2])}%', t[5]]
                                combination_second = ['', 'BUY', 1, symbol, type_group.iloc[j]['expiration'], type_group.iloc[j]['strike'], type_group.iloc[j]['type'], '', '', '', '', '', '', '', '']
                                combination_list.append([combination_first, combination_second])
            # print (f'VERTICAL {symbol} is done')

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
                                t = butterfly_combination_score(stock_price, type_group.iloc[i], middle_option.iloc[0], type_group.iloc[j])
                                if len(t) > 0:
                                    combination_first = ['BUTTERFLY', 'SELL', -1, symbol, type_group.iloc[i]['expiration'], type_group.iloc[i]['strike'], type_group.iloc[i]['type'], t[4], f'{t[0]}%', f'{t[1]}%', t[1], f'{t[2]}%', f'{t[3]}%', f'{abs(t[3] - t[2])}%', t[5]]
                                    combination_second = ['', 'BUY', 2, symbol, middle_option.iloc[0]['expiration'], middle_option.iloc[0]['strike'], middle_option.iloc[0]['type'], '', '', '', '', '', '', '', '']
                                    combination_third = ['', 'SELL', -1, symbol, type_group.iloc[j]['expiration'], type_group.iloc[j]['strike'], type_group.iloc[j]['type'], '', '', '', '', '', '', '', '']
                                    combination_list.append([combination_first, combination_second, combination_third])
            print (f'SPREAD {symbol} is done')
    def get_doublediagonal_spread(self, combination_list, option_data, stock_data, start, ed):

        return

    def getter(self, spread_type, db_selections):
        for db_selection in db_selections:
            print(db_selection)
            # GET DATA
            # print("downloading selected DB . . .")
            option_data = pd.read_csv(f"s3://stockproj/stockdb/options/{db_selection}options.csv",
                                    storage_options=storage_option)
            stock_data = pd.read_csv(f"s3://stockproj/stockdb/stocks/{db_selection}stocks.csv",
                                    storage_options=storage_option)
            # option_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\\options.csv")
            # stock_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\_PROJ\Price_Prediction\prediction\DataProcessor\\stocks.csv")
            option_data = option_data[option_data['volume'] != 0]

            # GET DIVIDEN PART
            # print("Dividing . . .")
            t = datetime.now()
            num_threads = 8
            match spread_type:
                case 'Vertical':
                    dividen_part = divider_two(option_data, num_threads)
                case 'Butterfly':
                    dividen_part = butterfly_divide(option_data, num_threads)
                case 'Double Diagonal':
                    dividen_part = doublediagonal_divide(option_data, num_threads)
                case 'Diagonal':
                    dividen_part = divider_two(option_data, num_threads)

            divide_duration = datetime.now() - t
            # GET SPREAD
            # print("getting spreads . . .")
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
            # print("Formatting response DataFrame . . .")
            column_names = ['Spread', 'Side', 'Qty', 'Symbol', 'Exp', 'Strike', 'Type', 'Mark', 'Prob Of Profit', 'Max Profit', 'PL/Margin', 'Front Vol', 'Back Vol', 'Vol Diff', 'Delta']
            combination_data = pd.DataFrame(new_list, columns=column_names)
            combination_data.to_csv(f"s3://stockproj/spreadresults/{db_selection}/{db_selection}_{spread_type}.csv",
                                    index=False,
                                    storage_options=storage_option)
            extra_duration = datetime.now() - t - divide_duration - spread_getting_duration
            # print("divide duration: ", divide_duration)
            # print("spread getting: ", spread_getting_duration)
            # print("extra duration: ", extra_duration)
            print("spread date: ", db_selection)
        return combination_data
    
