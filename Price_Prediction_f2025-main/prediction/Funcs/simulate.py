

class FSM_Scorer:
    def __init__(self) -> None:
        pass
    
    def scorer_verticalspread(self, option_data):
        vertical_spreads = []
        nums = len(option_data) * (len(option_data) - 1) / 2
        id = 0
        
        for expire, expire_group in option_data.groupby('expiration'):
            for option_type, type_group in expire_group.groupby('type'):
                type_group = type_group.reset_index(drop=True)
                length = len(type_group)
                for i in range(length):
                    for j in range(i + 1, length):
                        id += 1
                        print(id)
                        vertical_spreads.append((type_group.iloc[i], type_group.iloc[j]))
        # for i in range(len(option_data)):
        #     for j in range(i + 1, len(option_data)):
        #         id += 1
        #         print(f"{nums}/{id}")
        #         if option_data.iloc[i]['type'] == option_data.iloc[j]['type'] and option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']:
        #             vertical_spreads.append((option_data.iloc[i], option_data.iloc[j]))
        return vertical_spreads

    def find_butterfly_spreads(self, option_data):
        butterfly_spreads = []
        nums = len(option_data) * (len(option_data) - 1) / 2
        for i in range(len(option_data)):
            for j in range(i + 1, len(option_data)):
                middle_strike = (option_data.iloc[i]['strike'] + option_data.iloc[j]['strike']) / 2
                middle_option = option_data[(option_data['strike'] == middle_strike) & (option_data['expiration'] == option_data.iloc[i]['expiration'])]
                if not middle_option.empty:
                    butterfly_spreads.append((option_data.iloc[i], middle_option.iloc[0], option_data.iloc[j]))
        return butterfly_spreads

    def find_double_diagonal_spreads(self, option_data):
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

    def find_iron_condor_spreads(self, option_data):
        iron_condor_spreads = []
        for i in range(len(option_data)):
            for j in range(i + 1, len(option_data)):
                for k in range(len(option_data)):
                    for l in range(k + 1, len(option_data)):
                        if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] == option_data.iloc[k]['type'] == option_data.iloc[l]['type'] and
                                option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration'] == option_data.iloc[l]['expiration']):
                            iron_condor_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k], option_data.iloc[l]))
        return iron_condor_spreads

    def find_calendar_spreads(self, option_data):
        calendar_spreads = []
        for i in range(len(option_data)):
            for j in range(i + 1, len(option_data)):
                if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] and option_data.iloc[i]['strike'] == option_data.iloc[j]['strike']):
                    calendar_spreads.append((option_data.iloc[i], option_data.iloc[j]))
        return calendar_spreads

    def find_straddle_spreads(self, option_data):
        straddle_spreads = []
        for i in range(len(option_data)):
            for j in range(len(option_data)):
                if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                        option_data.iloc[i]['strike'] == option_data.iloc[j]['strike'] and
                        option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                    straddle_spreads.append((option_data.iloc[i], option_data.iloc[j]))
        return straddle_spreads

    def find_strangle_spreads(self, option_data):
        strangle_spreads = []
        for i in range(len(option_data)):
            for j in range(len(option_data)):
                if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                        option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                    strangle_spreads.append((option_data.iloc[i], option_data.iloc[j]))
        return strangle_spreads

    def find_iron_butterfly_spreads(self, option_data):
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

    def find_condor_spreads(self, option_data):
        condor_spreads = []
        for i in range(len(option_data)):
            for j in range(i + 1, len(option_data)):
                for k in range(len(option_data)):
                    for l in range(k + 1, len(option_data)):
                        if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] == option_data.iloc[k]['type'] == option_data.iloc[l]['type'] and
                                option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration'] == option_data.iloc[l]['expiration']):
                            condor_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k], option_data.iloc[l]))
        return condor_spreads

    def find_box_spreads(self, option_data):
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

    def find_ratio_spreads(self, option_data):
        ratio_spreads = []
        for i in range(len(option_data)):
            for j in range(len(option_data)):
                for k in range(len(option_data)):
                    if (option_data.iloc[i]['type'] == option_data.iloc[j]['type'] == option_data.iloc[k]['type'] and
                            option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration'] == option_data.iloc[k]['expiration']):
                        ratio_spreads.append((option_data.iloc[i], option_data.iloc[j], option_data.iloc[k]))
        return ratio_spreads

    def find_synthetic_long_stock(self, option_data):
        synthetic_long_stocks = []
        for i in range(len(option_data)):
            for j in range(len(option_data)):
                if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                        option_data.iloc[i]['strike'] == option_data.iloc[j]['strike'] and
                        option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                    synthetic_long_stocks.append((option_data.iloc[i], option_data.iloc[j]))
        return synthetic_long_stocks

    def find_synthetic_short_stock(self, option_data):
        synthetic_short_stocks = []
        for i in range(len(option_data)):
            for j in range(len(option_data)):
                if (option_data.iloc[i]['type'] == 'call' and option_data.iloc[j]['type'] == 'put' and
                        option_data.iloc[i]['strike'] == option_data.iloc[j]['strike'] and
                        option_data.iloc[i]['expiration'] == option_data.iloc[j]['expiration']):
                    synthetic_short_stocks.append((option_data.iloc[i], option_data.iloc[j]))
        return synthetic_short_stocks
