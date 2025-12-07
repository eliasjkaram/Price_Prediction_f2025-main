from datetime import datetime, timedelta
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
import pandas as pd
import numpy as np
import json
import os
# from tensorflow.keras.models import load_model
import boto3
import matplotlib
from django.contrib.auth.decorators import login_required
import uuid
import mimetypes
import shutil
from prediction import DAILY_MARKET_FIELDS, SIM_HEADER_LIST, AWS_ACCESS_KEY, SECRET_ACCESS_KEY
from prediction import filekey_getter, db_reader, lastestdate_getter
from prediction import Spread_Getter
import logging
from ..models import PredResult
from ..util import *

matplotlib.use('agg')

s3_client = boto3.client('s3',
                         aws_access_key_id = decrypt(AWS_ACCESS_KEY),
                         aws_secret_access_key = decrypt(SECRET_ACCESS_KEY)
                         )

storage_option = {
                    "key": decrypt(AWS_ACCESS_KEY),
                    "secret": decrypt(SECRET_ACCESS_KEY)
                }

# spread_get = Spread_Getter()

class NpEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            try:
                flag = np.isnan(obj)
            except:
                flag = False
            if flag:
                print("---")
                return ''
            else:
                return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NpEncoder, self).default(obj)

@login_required
def home(request):
    contents = s3_client.list_objects_v2(Bucket = "stockproj2", Prefix = 'marketdb')['Contents']
    
    keys = [content['Key'] for content in contents if '.csv' in content['Key']]
    date_lis = [key.split('/')[1] for key in keys]
    last_date = sorted(set(date_lis), reverse=True)[0]

    print("latest date: ", last_date)

    try:
        uoa_df = pd.read_csv(f"s3://stockproj2/marketdb/{last_date}/UOA-{last_date}.csv",
                            storage_options=storage_option)
        uoa_fields = list(uoa_df.columns)
        uoa_db = [list(uoa_df.iloc[i]) for i in range(len(uoa_df))]
        # print(uoa_fields)
    except:
        uoa_db = []

    try:
        his_df = pd.read_csv(f"s3://stockproj2/marketdb/{last_date}/HIS-{last_date}.csv",
                            storage_options=storage_option)
        his_fields = list(his_df.columns)
        his_db = [list(his_df.iloc[i]) for i in range(len(his_df))]
        # print(his_fields)
    except:
        his_db = []
    
    try:
        mas_df = pd.read_csv(f"s3://stockproj2/marketdb/{last_date}/MAS-{last_date}.csv",
                            storage_options=storage_option)
        mas_fields = list(mas_df.columns)
        mas_db = [list(mas_df.iloc[i]) for i in range(len(mas_df))]
        # print(mas_fields)
    except:
        mas_db = []

    prev_date = datetime.strptime(last_date, '%Y-%m-%d').date() - timedelta(days=1)
    DAILY_MARKET_FIELDS[2][2] = DAILY_MARKET_FIELDS[2][2][:-10] + str(prev_date)
    DAILY_MARKET_FIELDS[2][4] = DAILY_MARKET_FIELDS[2][4][:-10] + str(last_date)
    DAILY_MARKET_FIELDS[2][5] = DAILY_MARKET_FIELDS[2][5][:-10] + str(prev_date)
    DAILY_MARKET_FIELDS[2][7] = DAILY_MARKET_FIELDS[2][7][:-10] + str(last_date)
    print(DAILY_MARKET_FIELDS[2])
    # print(uoa_df)
    # print(his_df)
    # print(mas_df)

    response_dict_get = {"uoa_db": uoa_db, "fields": DAILY_MARKET_FIELDS}
    print("tb name: ", request.POST.getlist('tb-name'))
    if request.method == 'POST':
        match request.POST.getlist('tb-name')[0]:
            case 'uoa-tb': print(uoa_db)
            case 'his-tb': print(his_db)
            case 'mas-tb': print(mas_db)
    # response_dict_post = {"uoa_db": json.dumps(uoa_db, cls=NpEncoder), "his_db": json.dumps(his_db, cls=NpEncoder), "mas_db": json.dumps(mas_db, cls=NpEncoder), "fields": json.dumps(DAILY_MARKET_FIELDS, cls=NpEncoder)}
    match request.method:
        case 'GET': 
            return render(request, 'home.html', response_dict_get)
        case 'POST': 
            match request.POST.getlist('tb-name')[0]:
                case 'uoa-tb': response_dict_post = {"db": json.dumps(uoa_db, cls=NpEncoder), "field": json.dumps(DAILY_MARKET_FIELDS[0], cls=NpEncoder)}
                case 'his-tb': response_dict_post = {"db": json.dumps(his_db, cls=NpEncoder), "field": json.dumps(DAILY_MARKET_FIELDS[1], cls=NpEncoder)}
                case 'mas-tb': response_dict_post = {"db": json.dumps(mas_db, cls=NpEncoder), "field": json.dumps(DAILY_MARKET_FIELDS[2], cls=NpEncoder)}
                
            return JsonResponse(response_dict_post, status=200)
    # return JsonResponse({"uoa_db": json.dumps(uoa_db, cls=NpEncoder), "his_db": json.dumps(his_db, cls=NpEncoder), "mas_db": json.dumps(mas_db, cls=NpEncoder), "fields": json.dumps(DAILY_MARKET_FIELDS, cls=NpEncoder)}, status=200)

# def uploader(request):
#     if request.method == 'POST':
#         uploaded_files = request.FILES.getlist('files')
#         paths = request.POST.getlist('file_paths')

#         if upload_check(uploaded_files):
#             for file_name, path in zip(uploaded_files, paths):
#                 print("uploading file...")
#                 print("path: ", file_name)
#                 df = pd.read_csv(file_name)
#                 if 'options' in str(file_name):
#                     df.to_csv(  f"s3://stockproj/stock_db/options/{file_name}",
#                                 index=False,
#                                 storage_options=storage_option)
#                 elif 'stocks' in str(file_name):
#                     print("uploading... ", file_name)
#                     df.to_csv(f"s3://stockproj/stock_db/stocks/{file_name}",
#                             index=False,
#                             storage_options=storage_option)
#             return redirect('/')
#         else:
#             return
    
#     return redirect('')

# def updater(request):
#     contents = s3_client.list_objects_v2(Bucket = "stockproj", Prefix = 'stock_db/options')['Contents']
#     keys_all = [content['Key'] for content in contents if '.csv' in content['Key']]

#     print("Performing daily scraper . . .")
#     stock = pd.read_csv("prediction/DataProcessor/stocks.csv")
#     option = pd.read_csv("prediction/DataProcessor/options.csv")
#     # latest_data = download_latest_data()
#     [stock_cols, stock_fieldDB] = db_reader(stock)
#     [option_cols, option_fieldDB] = db_reader(option)
#
#     print(len(stock_fieldDB), len(stock_fieldDB[0]))
#     return JsonResponse({"stock_fields": json.dumps(stock_cols), "stock_DB": json.dumps(stock_fieldDB), "option_fields": json.dumps(option_cols), "option_DB": json.dumps(option_fieldDB)}, status=200)


@login_required
def predict(request):
    return render(request, 'predict.html')

# # @login_required
# def tester():
#     if not os.path.isfile('cronjob.log'):
#         with open('cronjob.log', 'w') as f:
#             f.write('#')

#     df = pd.DataFrame({"a": [1, 2, 3]}, columns=['a'])
#     logging.info(datetime.now())
#     logging.info("saving now . . .")
#     df.to_csv(  f"s3://stockproj/cron.csv",
#                                 index=False,
#                                 storage_options=storage_option)

@login_required
def Predictor(request):
    print('Loading csv files ...')
    file_keys = filekey_getter(s3_client, ['options'], limit=10)['options']

    pastData = []
    for key in file_keys:
        print(key)
        df = pd.read_csv(f"s3://stockproj/" + key,
                            storage_options=storage_option)
        pastData.append(df[:])

    df = pd.concat(pastData, ignore_index=True)

    print("model loading...")
    model = load_model('model.h5', compile = False)
    
    print("Predicting now . . .")
    grouped = df.groupby('contract')
    print(len(grouped), type(grouped), "--------------------")
    contracts = []
    premium = []
    count = 0
    curPredPos = 0
    for key, group in grouped:
        if(len(group) == len(file_keys)):
            count += 1
    cur = 0
    count = 1000
    underlying = []
    for key, group in grouped:
        if(len(group) == len(file_keys)):
            contracts.append(key)
            premium.append((group['bid'] + group['ask']) / 2)
            underlying.append(group['underlying'].iloc[0])
            cur += 1
            if cur % 1000 == 0:
                break
    print("premium len: ", len(premium))
    premium = np.array(premium)
    print("np premium shape: ", premium.shape)
    test = premium[:,1:] - premium[:,:-1]
    pred = np.array([[]])
    pred = np.transpose(pred)

    print("test shape: ", test.shape)
    print(int(count / len(file_keys) * 0), int(count / len(file_keys) * (0 + 1)))
    for i in range(len(file_keys)):
        pred = np.concatenate((pred, model.predict(test[int(count / len(file_keys) * i):int(count / len(file_keys) * (i + 1))]).round(4)))
    print(pred.shape)

    predf = pd.DataFrame()
    sorted_predf_top = pd.DataFrame()
    sorted_predf_bottom = pd.DataFrame()
    predf['underlying'] = underlying
    predf['contract'] = contracts
    predf['premium'] = premium[:,-1]
    predf['predict_value'] = pred.flatten()
    predf['predict_percent'] = predf['predict_value'] / predf['premium'] * 100
    sorted_predf_top = predf.sort_values(by='predict_value', ascending=False).reset_index(drop=True)
    sorted_predf_bottom = predf.sort_values(by='predict_value', ascending=True).reset_index(drop=True)
    
    [predf_cols, predf_fieldDB] = db_reader(predf)
    [top_cols, top_fieldDB] = db_reader(sorted_predf_top)
    [bottom_cols, bottom_fieldDB] = db_reader(sorted_predf_bottom)
    print(predf.head())
    print(len(predf_cols), len(predf_fieldDB[0]))
    print(len(top_cols), len(top_fieldDB[0]))
    print(len(bottom_cols), len(bottom_fieldDB[0]))

    current_datetime = datetime.now().strftime('%Y%m%d%H%M%S')
    random_string = str(uuid.uuid4().hex)
    filename = f'{current_datetime}_{random_string}'

    name_obj = PredResult.objects.create(filename = filename)
    print("id: ", name_obj.id)

    try:
        shutil.rmtree(f'{filename}')
    except:
        pass
    os.mkdir(f'{filename}')
    
    predf.to_csv(
        f"{filename}/{filename}_pred.csv")
    sorted_predf_top.to_csv(
        f"{filename}/{filename}_top.csv")
    sorted_predf_bottom.to_csv(
        f"{filename}/{filename}_bottom.csv")

    shutil.make_archive(f'{filename}', 'zip', filename)
    with open(f'{filename}.zip', 'rb') as f:
        s3_client.upload_fileobj(f, 'stockproj', f'predictresults/{filename}.zip')

    shutil.rmtree(f'{filename}')    
    os.remove(f'{filename}.zip')

    return JsonResponse({"predf_fields": json.dumps(predf_cols), "predf_DB": json.dumps(predf_fieldDB), "top_fields": json.dumps(top_cols), "top_DB": json.dumps(top_fieldDB), "bot_fields": json.dumps(bottom_cols), "bot_DB": json.dumps(bottom_fieldDB), "id": name_obj.id}, status=200)

@login_required
def downloadFile(request, id):
  history = PredResult.objects.get(id=id)
  file_name = history.filename

  pred_filepath     = f'{file_name}.zip'

  s3_client.download_file('stockproj', f"predictresults/{file_name}.zip", pred_filepath)
#   s3_client.download_file('stockproj', f"predictresults/{file_name}_top.csv", top_filepath)
#   s3_client.download_file('stockproj', f"predictresults/{file_name}_bottom.csv", bottom_filepath)

  with open(pred_filepath, 'rb') as f:
    pred_file_content = f.read()
  content_type, _ = mimetypes.guess_type(pred_filepath)
  response = HttpResponse(pred_file_content, content_type=content_type)
  file_name = pred_filepath.split('/')[-1]  # Extract the filename from the file path

  response['Content-Disposition'] = f'attachment; filename="{file_name}"'
  response['X-Download-Options'] = 'noopen'

  return response

@login_required
def spread_init(request):
    # keys = filekey_getter(s3_client, ['options'], 0)['options']
    # titles = [key.split("/")[-1][:10] for key in keys]
    titles = lastestdate_getter(client=s3_client, prefix='spreadresults')
    titles = sorted(titles)
    print("titles: ", len(titles))
    # titles = ['2012-01-02', '2012-01-03']
    return render(request, 'spread_view.html', {"titles": titles})

@login_required
def spread_view(request):
    # VERTICAL, BUTTTERFLY, DOUBLE DIAGONAL
    db_selection = request.POST.getlist('db')[0]
    spread_type = request.POST.getlist('type')[0]
    print("type: ", spread_type)
    print("getting now...")
    t = datetime.now()

    # keys = filekey_getter(s3_client, ['options'], 0)['options']
    # titles = [key.split("/")[-1][:10] for key in keys]
    
    # spread_res = spread.spread_getter(spread_type, db_selection)
    # spread_res = spread_get.getter(spread_type, titles)
    spread_res = pd.read_csv(f"s3://stockproj2/spreadresults/{db_selection}/{db_selection}_{spread_type}.csv",
                         storage_options=storage_option)
    print("duration: ", datetime.now() - t)
    print("got it!")
    [spread_cols, spread_DB] = db_reader(spread_res)

    return JsonResponse({"spread_cols": json.dumps(spread_cols), "spread_DB": json.dumps(spread_DB)})

@login_required
def simulation(request):
    # keys = filekey_getter(s3_client, ['options'], 0)['options']
    # titles = [key.split("/")[-1][:10] for key in keys]
    titles = lastestdate_getter(client=s3_client, prefix='simulateresults')
    titles = sorted(titles)

    return render(request, 'simulation.html', {"titles": titles})

@login_required
def simulator(request):
    print("simulating . . .")
    # trader = DayTraderFSM(request.POST.getlist('asset')[0])
    # trader_id = int(request.POST.getlist('trader_id')[0])

    t = datetime.now()
    # num_traders = int(request.POST.getlist('num_trd')[0])
    sim_date = request.POST.getlist('sim_d')[0]
    
    # states = state_getter()
    # print(states)
    print("Initializing . . .")
    trader = DayTraderFSM(sim_date)
    # template = loader.get_template("simulation.html")

    keys = filekey_getter(s3_client, ['options'], 0)['options']
    titles = [key.split("/")[-1][:10] for key in keys]

    # option_data = pd.read_csv(f"s3://stockproj/stockdb/options/{titles[-1]}options.csv",
    #                           storage_options=storage_option)
    # stock_data = pd.read_csv(f"s3://stockproj/stockdb/stocks/{titles[-1]}stocks.csv",
    #                           storage_options=storage_option)
    # option_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\Price_Prediction\prediction\DataProcessor\options.csv")
    # stock_data = pd.read_csv("E:\work\Daily\\5_14\kingpanda\Price_Prediction\prediction\DataProcessor\stocks.csv")
    print("Modeling FSM . . .")
    trading_result = trader.trade()
    # trading_result = [['VERTICAL', 2, "A130119C00018000",	"A",	"1/19/2013",	"call",	"18",	"A",	"22.3",	"",	"25.6",	"",	"0",	"0",	"1/3/2013",	"1",	"0",	"-0.0545",	"0",	"0.2532"],
    #                   ['', '', "A130119C00018000",	"A",	"1/19/2013",	"call",	"18",	"A",	"22.3",	"",	"25.6",	"",	"0",	"0",	"1/3/2013",	"1",	"0",	"-0.0545",	"0",	"0.2532"]]
    args = {'sim_res': trading_result, "headers": SIM_HEADER_LIST}
    print("simulate duration: ", datetime.now() - t)
    # print(trading_result)

    # # Get trading predictions
    # all_traders_results = trader.simulate_trader()
    # # print(all_traders_results)
    # results_df = pd.DataFrame(all_traders_results).T
    # print(results_df)

    # trader_id = random.choice(range(trader.sim_days))

    # # Plot performance of a sample trader
    # plt.figure(figsize=(14, 8))
    # plt.plot(results_df[trader_id], color='lightgrey', alpha=0.3)
    # plt.plot(results_df.mean(axis=1), label='Average Performance', color='blue')
    # plt.xlabel('Trader')
    # plt.ylabel('Portfolio Value')
    # plt.legend()
    # plt.title('Simulated Portfolio Performance Over Time')
    # plt.grid(True)

    # buf = io.BytesIO()
    # plt.savefig(buf, format = 'png')
    # plt.close()
    # buf.seek(0)
    # string = base64.b64encode(buf.getvalue()).decode('utf-8')
    # uri = f'data:image/png;base64,{urllib.parse.quote(string)}'
    # args = {'image': uri}

    return JsonResponse(args, status=200)
    # return render(request, 'simulation.html', {"aa": [123]})
    # return redirect('/simulation')
