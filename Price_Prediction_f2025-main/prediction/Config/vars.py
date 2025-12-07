SPREAD_DIVIDER_DICT = {
        'Vertical': 'divider_two',
        'Butterfly': 'butterfly_divide',
        'Double Diagonal': 'doublediagonal_divide',
        'Diagonal': 'divider_two'
    }

SPREAD_GETTER_DICT = {
        'Vertical': 'get_vertical_spread',
        'Butterfly': 'get_butterfly_spread',
        'Double Diagonal': 'get_doublediagonal_spread',
        'Diagonal': 'get_diagonal_spread'
    }

SPREAD_SEEKER_DICT = {
        'Vertical': 'find_vertical_spreads',
        'Butterfly': 'find_butterfly_spreads',
        'Double Diagonal': 'find_double_diagonal_spreads',
        'Iron Condor': 'find_iron_condor_spreads',
        'Calendar': 'find_calendar_spreads',
        'Straddle': 'find_straddle_spreads',
        'Strangle': 'find_strangle_spreads',
        'Iron Butterfly': 'find_iron_butterfly_spreads',
        'Condor': 'find_condor_spreads',
        'Box': 'find_box_spreads',
        'Ratio': 'find_ratio_spreads',
        'Synthetic Long': 'find_synthetic_long_stock',
        'Synthetic Short': 'find_synthetic_short_stock',
    }

SPREAD_LIST = [
        'Vertical', 
        'Butterfly', 
        # 'Double Diagonal', 
        # 'Iron Condor', 
        # 'Calendar', 
        # 'Straddle', 
        # 'Strangle', 
        # 'Iron Butterfly', 
        # 'Condor', 
        # 'Box', 
        # 'Ratio', 
        # 'Synthetic Long', 
        # 'Synthetic Short'
    ]

MATH_MODEL_LIST = [
        'binomial_price',
        'mc_price',
        'black_scholes_merton_price',
        'heston_price',
        'bachelier_price',
        'barone_adesi_whaley_price',
        'geske_price',
        'whaley_price',
        'trinomial_tree_price',
        'finite_difference_price',
        'local_volatility_price',
        'jump_diffusion_price',
        'sabr_price',
    ]

DAILY_MARKET_FIELDS = [['#', 'Symbol', 'Price', 'Type', 'Strike', 'Expiration', 'Bid', 'Ask', 'Midpoint', 'Volume', 'OpInt', 'Vol/OpInt▼', 'IV', 'Delta', 'Quote Date'], ['#', 'Symbol', 'Price', 'Volume', 'OpInt', 'IV▼', 'Quote Date'], ['#', 'Symbol', 'Prev. Price\n2024-08-08', 'Price\nChange', 'Price\n2024-08-09', 'Prev. Volume\n2024-08-08', 'Volume\nChange', 'Volume▼\n2024-08-09']]

SCORER_DICT = {
    'Vertical': 'scorer_verticalspread',
    'Butterfly': 'scorer_butterflyspread',
    'Double Diagonal': 'scorer_doublediagonalspread',
    'Iron Condor': 'scorer_ironcondorspread',
    'Calendar': 'scorer_calendarspread',
    'Straddle': 'scorer_straddlespread',
    'Strangle': 'scorer_stranglespread',
    'Iron Butterfly': 'scorer_ironbutterflyspread',
    'Condor': 'scorer_condorspread',
    'Box': 'scorer_boxspread',
    'Ratio': 'scorer_ratiospread',
    'Synthetic Long': 'scorer_syntheticlongspread',
    'Synthetic Short': 'scorer_syntheticshortspread'
}

SIM_HEADER_LIST = [
    "spread type",
    "score",
    "contract",
    "underlying",
    "expiration",
    "type",
    "strike",
    "style",
    "bid",
    "bid_size",
    "ask",
    "ask_size",
    "volume",
    "open_interest",
    "quote_date",
    "delta",
    "gamma",
    "theta",
    "vega",
    "implied_volatility"
]

# AWS_ACCESS_KEY = "BLJB58DSZ4OPQDIBZ5OH"
AWS_ACCESS_KEY = "BLJB5NUXNT3DS5O8HD8S"

# SECRET_ACCESS_KEY = "27Dgx3H4,L[,X6Omhx15Y23LCcVzH{6XOxjMXTqK"
SECRET_ACCESS_KEY = "pNle1YsQETXrcBQ7vkxbkhuwy16f540vRb4leYWI"

STOCKTRADE_WORKING = ['Time', 'Side', 'Qty', 'Symbol', 'Trade Price', 'Expiration', 'Predicted Price']

STOCKTRADE_HISTORY = ['Time', 'Trade Price', 'Expiration', 'Exp Price', 'Side', 'Qty', 'Symbol', 'Expected Profit', 'Real Profit', 'Used Model']

MODELVIEW_FIELDS = ['Name', 'Input Window', 'Output Window', 'Loss', 'Creation Date']

MODEL_CONFIG = {
    '2.0': {
        'feature_size': 200,
        'num_heads': 10,
        'num_layers': 2,
        'num_encoder': 2
    },
    '2.1': {
        'feature_size': 200,
        'num_heads': 10,
        'num_layers': 2,
        'num_encoder': 2
    },
    '2.2': {
        'feature_size': 40,
        'num_heads': 10,
        'num_layers': 2,
        'num_encoder': 1
    },
}