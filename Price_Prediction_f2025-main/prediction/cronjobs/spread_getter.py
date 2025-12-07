from datetime import datetime, timedelta
import boto3
from dotenv import load_dotenv
import os
from prediction import SPREAD_LIST
from prediction import lastestdate_getter, filekey_getter
from prediction import Spread_Getter
import logging

logging.basicConfig(filename='cronjob.log', level=logging.INFO)

load_dotenv('prediction/.env')

s3_client = boto3.client('s3',
                         aws_access_key_id = os.getenv('AWS_ACCESS_KEY'),
                         aws_secret_access_key = os.getenv('SECRET_ACCESS_KEY')
                         )

storage_option = {
                    "key": os.getenv('AWS_ACCESS_KEY'),
                    "secret": os.getenv('SECRET_ACCESS_KEY')
                }

def main():
    logging.info(datetime.now())
    logging.info("creating spread now . . .")
    origindb_date = filekey_getter(client=s3_client, folder_options=['options'])['options'][-1].split("/")[-1][:10]
    spreaddb_date = lastestdate_getter(client=s3_client, prefix='spreadresults')
    print(origindb_date, spreaddb_date)
    spread_getter = Spread_Getter()

    t = datetime.now()
    if origindb_date == spreaddb_date:
        pass
    else:
        # spread_getter.getter(spread_type='Vertical', db_selection=origindb_date)
        spread_getter.getter(spread_type='Vertical', db_selection='2013-01-02')
    logging.info(datetime.now())
    logging.info("created spread ")
    print("spread_getter duration: ", datetime.now() - t)