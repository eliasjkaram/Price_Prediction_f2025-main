import pandas as pd

def divider_two(option_data: pd.DataFrame, divide_count: int):
    count = 0
    for symbol, symbol_group in option_data.groupby('underlying'):
        for expire, expire_group in symbol_group.groupby('expiration'):
            for option_type, type_group in expire_group.groupby('type'):
                type_group = type_group.reset_index(drop=True)
                length = len(type_group)
                count += length * (length - 1) / 2
    
    cur = 0
    divide_part = [0]
    symbol_index = 0
    for symbol, symbol_group in option_data.groupby('underlying'):
        for expire, expire_group in symbol_group.groupby('expiration'):
            for option_type, type_group in expire_group.groupby('type'):
                type_group = type_group.reset_index(drop=True)
                length = len(type_group)
                cur += length * (length - 1) / 2
        if cur >= count / divide_count:
            divide_part.append(symbol_index)
            cur -= count / divide_count
        symbol_index += 1
    return divide_part

def butterfly_divide(option_data: pd.DataFrame, divide_count: int):
    count = 0
    for symbol, symbol_group in option_data.groupby('underlying'):
        for expire, expire_group in symbol_group.groupby('expiration'):
            for option_type, type_group in expire_group.groupby('type'):
                type_group = type_group.reset_index(drop=True)
                length = len(type_group)
                count += (length * (length + 1) * (2 * length + 1) / 12 + length * (length + 1) / 4)
    
    cur = 0
    divide_part = [0]
    symbol_index = 0
    for symbol, symbol_group in option_data.groupby('underlying'):
        for expire, expire_group in symbol_group.groupby('expiration'):
            for option_type, type_group in expire_group.groupby('type'):
                type_group = type_group.reset_index(drop=True)
                length = len(type_group)
                cur += (length * (length + 1) * (2 * length + 1) / 12 + length * (length + 1) / 4)
        if cur >= count / divide_count:
            divide_part.append(symbol_index)
            cur -= count / divide_count
        symbol_index += 1
    return divide_part

def doublediagonal_divide(option_data: pd.DataFrame, divide_count: int):
    
    return
