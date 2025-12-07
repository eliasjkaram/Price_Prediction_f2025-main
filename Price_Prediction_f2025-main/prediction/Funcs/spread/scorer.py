from datetime import datetime
from scipy.stats import norm


def vertical_combination_score(stock_price, option1, option2):

    """ calculate probability_of_profit """
    if option1['type'] == 'call':
        long_option = option1 if option1['strike'] < option2['strike'] else option2
        short_option = option2 if option1['strike'] >= option2['strike'] else option2
        
        net_premium = short_option['bid'] - long_option['ask']
        breakeven = long_option['strike'] + net_premium
    else:  # for put
        long_option = option1 if option1['strike'] > option2['strike'] else option2
        short_option = option2 if option1['strike'] <= option2['strike'] else option2
        
        net_premium = short_option['bid'] - long_option['ask']
        breakeven = long_option['strike'] - net_premium
    
    # Calculate days to expiration
    expiry_date = datetime.strptime(long_option['expiration'], '%Y-%m-%d')
    quote_date = datetime.strptime(long_option['quote_date'], '%Y-%m-%d')
    days_to_expiry = (expiry_date - quote_date).days
    
    # Estimate standard deviation at expiration
    avg_volatility = (long_option['implied_volatility'] + short_option['implied_volatility']) / 2
    std_dev = avg_volatility * (days_to_expiry ** 0.5) * stock_price
    
    # Calculate PoP using the standard normal distribution
    if long_option['type'] == 'call':
        probability_of_profit = 1 - norm.cdf((breakeven - stock_price) / std_dev)
    else:  # for put
        probability_of_profit = norm.cdf((breakeven - stock_price) / std_dev)
    
    if probability_of_profit < 0.98:
        return []
    """ calculate max_profit_percentage """
    net_premium = short_option['bid'] - long_option['ask']

    if net_premium > 0:  # Credit Spread
        max_profit = net_premium
        capital_required = abs(option2['strike'] - option1['strike']) - net_premium
    else:  # Debit Spread
        max_profit = abs(option2['strike'] - option1['strike']) + net_premium
        capital_required = -net_premium  # Since net_premium is negative for a debit spread
    if capital_required == 0:
        max_profit_percentage = 0
    else:
        max_profit_percentage = (max_profit / capital_required) * 100
    if max_profit_percentage <= 0:
        return []
    """ calculate front and back volume """
    volume1 = option1['volume']
    volume2 = option2['volume']

    # Calculate front and back volume percentages
    total_volume = volume1 + volume2
    if total_volume == 0:
        front_volume_percentage = back_volume_percentage = 0
    else:
        front_volume_percentage = (volume1 / total_volume) * 100
        back_volume_percentage = 100 - front_volume_percentage
    
    """ calculate the mark and delta"""
    mark1 = (option1['bid'] + option1['ask']) / 2
    mark2 = (option2['bid'] + option2['ask']) / 2
    delta1 = option1['delta']
    delta2 = option2['delta']

    # Determine the spread type (debit or credit)
    # Note: This assumes both options are of the same type (either both calls or both puts)
    if option1['strike'] < option2['strike']:
        mark =  mark2 - mark1  # Debit spread
        delta = delta2 - delta1
    else:
        mark = mark1 - mark2  # Credit spread
        delta = delta1 - delta2
    
    return probability_of_profit * 100, max_profit_percentage, front_volume_percentage, back_volume_percentage, mark, delta

def butterfly_combination_score(stock_price, lower_option, middle_option, upper_option):
    """ calculate probability_of_profit """
    if lower_option['type'] == 'call':
        net_premium = lower_option['ask'] - 2 * middle_option['bid'] + upper_option['ask']
    else:  # for put
        net_premium = upper_option['ask'] - 2 * middle_option['bid'] + lower_option['ask']
    
    # Calculate breakeven points
    lower_breakeven = lower_option['strike'] + net_premium
    upper_breakeven = upper_option['strike'] - net_premium
    
    # Calculate days to expiration
    expiry_date = datetime.strptime(middle_option['expiration'], '%Y-%m-%d')
    quote_date = datetime.strptime(middle_option['quote_date'], '%Y-%m-%d')

    # Using implied volatility of the middle strike to estimate standard deviation at expiration
    days_to_expiry = (expiry_date - quote_date).days
    std_dev = middle_option['implied_volatility'] * (days_to_expiry ** 0.5)
    
    # Using properties of the log-normal distribution to estimate PoP
    pop_lower = norm.cdf((lower_breakeven - stock_price) / std_dev)
    pop_upper = 1 - norm.cdf((upper_breakeven - stock_price) / std_dev)
    
    probability_of_profit = pop_upper + pop_lower
    
    if probability_of_profit < 0.98 or probability_of_profit >= 0.9999:
        return []
    
    """ calculate max_profit_percentage """
    if (lower_option['ask'] + lower_option['bid'] + upper_option['ask'] + upper_option['bid']) == (middle_option['ask'] + middle_option['bid']) * 2:
        return []
    lower_buy_price = (lower_option['ask'] + lower_option['bid']) / 2
    middle_sell_price = (middle_option['ask'] + middle_option['bid']) / 2
    high_buy_price = (upper_option['ask'] + upper_option['bid']) / 2
    # Buy 1 lower strike price option cost
    lower_cost = lower_buy_price
    
    # Sell 2 middle strike price option credit
    middle_credit = 2 * middle_sell_price
    
    # Buy 1 higher strike price option cost
    higher_cost = high_buy_price

    # Calculate average implied volatility and open interest
    avg_implied_volatility = (lower_option['implied_volatility'] + middle_option['implied_volatility'] + upper_option['implied_volatility']) / 3
    avg_open_interest = (lower_option['open_interest'] + middle_option['open_interest'] + upper_option['open_interest']) / 3

    # Calculate net premium received
    net_debit = lower_cost + higher_cost - middle_credit
    net_debit *= (1 - avg_implied_volatility)
    net_debit *= (1 - avg_open_interest / 10000)

    if net_debit == 0:
        return []
    # Calculate the maximum profit 
    max_profit = (middle_option['strike'] - lower_option['strike']) - net_debit
    
    # Calculate the maximum profit percentage
    max_profit_percentage = (net_debit / max_profit) * 100

    if max_profit_percentage <= 20:
        return []
    """ calculate front and back volume """
    lower_volume = lower_option['volume']
    middle_volume = middle_option['volume']
    higher_volume = upper_option['volume']
    
    # Calculate Front and Back volumes
    front_volume = middle_volume * 2
    back_volume = lower_volume + higher_volume
    total_volume = front_volume + back_volume

    front_volume_percentage = (front_volume / total_volume) * 100
    back_volume_percentage = (back_volume / total_volume) * 100

    """ calculate the mark"""
    marks = [(option['bid'] + option['ask']) / 2 for option in [lower_option, middle_option, upper_option]]
    spread_mark = marks[0] - 2 * marks[1] + marks[2]

    """ calculate the delta"""
    spread_delta = lower_option['delta'] - 2 * middle_option['delta'] + upper_option['delta']

    return probability_of_profit * 100, max_profit_percentage, front_volume_percentage, back_volume_percentage, spread_mark, spread_delta

def doublediagonal_combination_score():
    
    return
