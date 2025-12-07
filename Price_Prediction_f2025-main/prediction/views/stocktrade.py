from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.http import JsonResponse
import boto3
import json
from datetime import datetime, timedelta
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import os
import time
from prediction import AWS_ACCESS_KEY, SECRET_ACCESS_KEY, STOCKTRADE_WORKING, STOCKTRADE_HISTORY, MODELVIEW_FIELDS, MODEL_CONFIG
from ..util import decrypt
from ..models import AIModel, Cash_Portfolio, TradingHistory
from ..stock_prediction.transfV2_0 import TransformerV2, Trainer, DataBuilder

s3_client = boto3.client('s3',
                         aws_access_key_id = decrypt(AWS_ACCESS_KEY),
                         aws_secret_access_key = decrypt(SECRET_ACCESS_KEY)
                         )
BUCKET_NAME = "stockproj2"
MODEL_PATH = "models/transf"
STOCK_PATH = "stockdb/stocks"

def datetime_handler(x):
    if isinstance(x, datetime):
        return x.isoformat()
    
def s3model_info_getter():
    response = s3_client.list_objects_v2(Bucket=BUCKET_NAME,
                                         Prefix=MODEL_PATH)
    keys = [item['Key'] for item in response['Contents']]

    model_names = []
    for key in keys:
        if '.pt' in key:
            model_names.append(key.replace('.pt', ''))

    model_infos = []
    for model_name in model_names:
        s3_obj = s3_client.get_object(Bucket=BUCKET_NAME,
                                      Key=model_name+".json")
        json_content = s3_obj['Body'].read().decode()

        model_infos.append(json.loads(json_content))

    return model_infos

def lateststocklist_getter():
    response = s3_client.list_objects_v2(Bucket = BUCKET_NAME, Prefix = STOCK_PATH)
    contents = response['Contents']

    while len(response['Contents']) == 1000:
        token = response['NextContinuationToken']
        response = s3_client.list_objects_v2(Bucket = BUCKET_NAME, Prefix = STOCK_PATH, ContinuationToken=token)
        contents.extend(response['Contents'])

    key = [content['Key'] for content in contents if '.csv' in content['Key']][-1]

    df = pd.read_csv(f"s3://stockproj2/{key}",
                     storage_options={
                         "key": decrypt(AWS_ACCESS_KEY),
                         "secret": decrypt(SECRET_ACCESS_KEY)
                     })
    
    return list(df['symbol'])

@login_required
def s3model_view(request):
    model_infos = s3model_info_getter()
    print(model_infos)

    return render(request, 'stocktrade.html', {"model_infos": model_infos})

@login_required
def s3model_download(request):
    download_list = request.POST.getlist('m_names')
    print("models to download -->", download_list)

    if not os.path.isdir('models'):
        os.mkdir('models')

    local_models = [model.modelname for model in AIModel.objects.all()]
    print("local models -->", local_models)
    for model_name in download_list:
        if model_name not in local_models:
            s3_client.download_file(Bucket=BUCKET_NAME, Key=f'models/transf/{model_name}.pt', Filename=f'models/{model_name}.pt')
            s3_client.download_file(Bucket=BUCKET_NAME, Key=f'models/transf/{model_name}.json', Filename=f'models/{model_name}.json')

            with open(f'models/{model_name}.json') as f:
                d = json.load(f)
            
            creation_time = d['modelcreation_time'].split("_")[0]
            AIModel.objects.create(modelname=d['model_name'],
                                input_window=d['input_window'],
                                output_window=d['output_window'],
                                loss=d['loss'],
                                modelcreation_time=datetime.strptime(creation_time, '%Y-%m-%d')
                                )
    return JsonResponse({'status': json.dumps([200])}, status=200)

@login_required
def model_delete(request):
    loss = request.POST.getlist('loss')[0]
    print(AIModel.objects.filter(modelname='transf_v2.0').values()[0]['loss'])
    AIModel.objects.filter(loss=loss).delete()

@login_required
def cash_topup(request):
    # topup_amt = request.POST.getlist('amt')[0]
    # print("amt: ", topup_amt)
    cash_obj = Cash_Portfolio.objects.filter(id=1)[0]
    cash_obj.cash_portfolio = cash_obj.cash_portfolio + float(500)
    cash_obj.save()

    return render(request, 'stocktrade.html', {'cashamt': cash_obj})

@login_required
def price_estimate(request):
    def realprice_getter(input_arr, predicted_arr):
        origin_ = [np.log(input_arr[0])]
        origin_.extend(predicted_arr+np.log(origin[0]))

        return origin_

    # time.sleep(10)
    stock_name = request.POST.getlist('stock')[0]
    # expiration = request.POST.getlist('expiration')[0]
    model_name = request.POST.getlist('model')[0]
    input_window = AIModel.objects.filter(modelname=model_name).values()[0]['input_window']
    output_window = AIModel.objects.filter(modelname=model_name).values()[0]['output_window']
    loss = AIModel.objects.filter(modelname=model_name).values()[0]['loss']

    duration = [-30, -1]
    USE_CUDA = torch.cuda.is_available()
    device = torch.device('cuda:0' if USE_CUDA else 'cpu')
    model = TransformerV2().to(device)
    model.load_state_dict(torch.load(f'models/{model_name}.pt', weights_only=False, map_location=torch.device('cpu')))

    data_builder = DataBuilder(stock_name=stock_name, 
                                timepoint="Close", 
                                duration=[-30, -1],
                                input_window=input_window,
                                output_window=output_window,
                                split_rate=1,
                                device = device)
    input_sequence, _ = data_builder.sequencedata_getter()
    current_price = list(data_builder.df_downloader()['Close'])[-1]
    trainer = Trainer(model=model,
                        batch_size=100,
                        lr=5*1e-5,
                        criterion=nn.MSELoss(),
                        scheduler_stepsize=1.0,
                        scheduler_gamma=0.95,
                        N_EPOCHS=150,
                        input_window=input_window)
    
    print("Making Predictions . . .")
    predicted_seq = torch.Tensor(0)
    real_seq = torch.Tensor(0)
    for i in range(0, len(input_sequence) - 1):
        data, targets = trainer.get_batch(input_sequence, i, 1)
        # trainer.optimizer.zero_grad()
        predicted_seq = torch.cat((predicted_seq, model(data)[-1].view(-1).cpu()), 0)
        real_seq = torch.cat((real_seq, targets[-1].view(-1).cpu()), 0)

    prediction_log = predicted_seq.detach().numpy()
    real_log = real_seq.detach().numpy()

    if duration[1] == -1:
        origin = data_builder.df_downloader().Close[duration[0]:]
        origin = np.array(origin[origin != 0])
    else:
        origin = data_builder.df_downloader().Close[duration[0]:duration[1]]
        origin = np.array(origin[origin != 0])

    prediction = realprice_getter(origin, prediction_log)

    print("real: ", origin[-1])
    print("model predictin: ", np.exp(prediction))

    return JsonResponse({"symbol": json.dumps([stock_name]), "current_price": [round(current_price, 1)], "predicted_price": json.dumps([round(np.exp(prediction[0]), 1)]), "model_name": [model_name], "input_window": [input_window], "output_window": [output_window], "loss": [round(loss, 4)]}, status=200)

@login_required
def trade(request):
    print("--", request.POST.getlist('side')[0], request.POST.getlist('qty')[0], request.POST.getlist('current_price')[0], request.POST.getlist('symbol')[0], request.POST.getlist('current_price')[0], request.POST.getlist('pred_price')[0], request.POST.getlist('model_name')[0])
    side = request.POST.getlist('side')[0]
    qty = int(float(request.POST.getlist('qty')[0]))
    symbol = request.POST.getlist('symbol')[0]
    trade_price = float(request.POST.getlist('current_price')[0])
    predicted_price = float(request.POST.getlist('pred_price')[0])
    modelname = request.POST.getlist('model_name')[0]
    input_window = AIModel.objects.filter(modelname=modelname).values()[0]['input_window']
    output_window = AIModel.objects.filter(modelname=modelname).values()[0]['output_window']
    loss = AIModel.objects.filter(modelname=modelname).values()[0]['loss']
    

    starttime = datetime.now().date()
    expiration = starttime + timedelta(days=10)
    creation_time = AIModel.objects.filter(modelname=modelname).values()[0]['modelcreation_time']

    TradingHistory.objects.create(working_mode=True,
                                  starttime=starttime,
                                  side=side,
                                  qty=qty,
                                  symbol=symbol,
                                  trade_price=trade_price,
                                  expiration=expiration,
                                  predicted_price=predicted_price,
                                  exp_price=0,
                                  expected_profit=predicted_price-trade_price,
                                  real_profit=0,
                                  model_name=modelname,
                                  input_window=input_window,
                                  output_window=output_window,
                                  loss=loss,
                                  modelcreation_time=creation_time)
    
    return JsonResponse({"status": ['success']}, status=200)

@login_required
def tradeworking_view(request):
    working_infos = TradingHistory.objects.filter(working_mode=True)
    for working_info in working_infos:
        print(working_info)

@login_required
def tradeview_init(request):
    history_infos = TradingHistory.objects.filter(working_mode=True)
    response_data = []
    for history_info in history_infos:
        response_data.append([str(history_info.starttime), history_info.side, history_info.qty, history_info.symbol, history_info.trade_price, str(history_info.expiration), history_info.predicted_price])
    
    latest_stock_list = lateststocklist_getter()
    
    model_infos = AIModel.objects.all()
    for model_info in model_infos:
        print(model_info.modelcreation_time)

    s3model_infos = s3model_info_getter()
    print(s3model_infos[0])
    
    return render(request, 'stocktrade.html', {'request': request, 'titles': STOCKTRADE_WORKING, 'data': response_data, 'stocklist': latest_stock_list, 'modeltitles': MODELVIEW_FIELDS, 'modelinfos': model_infos, "s3model_infos": s3model_infos})

@login_required
def tradeview(request):
    match request.method:
        case 'GET':
            working_mode = True
            title = STOCKTRADE_WORKING
        case 'POST':
            working_mode = request.POST.getlist('working-mode')[0] == 'Working'
            if working_mode: title = STOCKTRADE_WORKING
            else: title = STOCKTRADE_HISTORY
    
    history_infos = TradingHistory.objects.filter(working_mode=working_mode)
    response_data = []
    for history_info in history_infos:
        if working_mode:
            response_data.append([str(history_info.starttime), history_info.side, history_info.qty, history_info.symbol, history_info.trade_price, str(history_info.expiration), history_info.predicted_price])
        else:
            response_data.append([str(history_info.starttime), history_info.trade_price, str(history_info.expiration), history_info.exp_price, history_info.side, history_info.qty, history_info.symbol, history_info.expected_profit, history_info.real_profit])
    
    history_dict = {"data": json.dumps(response_data, default=datetime_handler), 'titles': json.dumps(title)}

    return JsonResponse(history_dict, status=200)

@login_required
def priceupdater(request):
    print("current time ====================== >>>", datetime.now())

def tester():
    print('job is called')