from django.urls import path
from .views import prediction, stocktrade

app_name = 'prediction'

urlpatterns = [
    path('', prediction.home, name='home'),
    path('predict', prediction.predict, name='predict'),
    path('Predicter', prediction.Predictor, name='predictor'),
    path('spread_init', prediction.spread_init, name='spread_init'),
    path('spread_view', prediction.spread_view, name='spread_view'),
    path('simulation', prediction.simulation, name='simulation'),
    path('simulator', prediction.simulator, name='sim_init'),
    path('download-predict/<id>', prediction.downloadFile, name='download-file'),
    path('trading/stocks', stocktrade.tradeview_init, name='stocktradeinit'),
    path('trading/stocks/s3modelview', stocktrade.s3model_view, name='s3stockmodel_view'),
    path('trading/stocks/s3modeldownload', stocktrade.s3model_download, name='s3stockmodel_download'),
    path('trading/stocks/modeldelete', stocktrade.model_delete, name='stockmodel_delete'),
    path('trading/stocks/cash_topup', stocktrade.cash_topup, name='stockcash_topup'),
    path('trading/stocks/price_estimate', stocktrade.price_estimate, name='stockestimate'),
    path('trading/stocks/trade', stocktrade.trade, name='stocktrade'),
    path('trading/stocks/workingview', stocktrade.tradeworking_view, name='stockworkingview'),
    path('trading/stocks/Working', stocktrade.tradeview, name='stockhistoryview'),
    path('trading/stocks/History', stocktrade.tradeview, name='stockhistoryview'),
    path('trading/stocks/priceupdater', stocktrade.priceupdater, name='stockpriceupdate'),
]