from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium import webdriver
import os
import shutil
import time
import logging
import boto3
from prediction import AWS_ACCESS_KEY, SECRET_ACCESS_KEY, decrypt

SUBSCRIPTION_URL = 'https://optiondata.org/subscription.html?token=fcdjk345'
MARKET_URL = 'https://optiondata.org/market.html'
DOWNLOAD_DIRECTORY = '/root/snap/chromium/3036/Downloads'

s3_client = boto3.client('s3',
                        aws_access_key_id=decrypt(AWS_ACCESS_KEY),
                        aws_secret_access_key=decrypt(SECRET_ACCESS_KEY))

def setup_logger():
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s - %(levelname)s - %(message)s',
                        handlers=[logging.StreamHandler()])
setup_logger()

def list_s3_objs(s3_client, aws_base_kwargs):
    obj_list = []
    aws_all_kwargs = aws_base_kwargs
    while True:
        response = s3_client.list_objects_v2(**aws_all_kwargs)
        try:
            obj_list.extend([content['Key'].split('/')[-1] for content in response['Contents']])
        except:
            val = aws_all_kwargs['Prefix']
            print(f'Invalid S3_Bucket Dir: {val}')
            raise

        if not response['IsTruncated']:
            break
        else:
            aws_all_kwargs['ContinuationToken'] = response['NextContinuationToken']
        
    return obj_list

def configure_chrome_options():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    # prefs = {'download.default_directory': download_directory,
    #     'profile.default_content_setting_values.automatic_downloads': 1}
    # chrome_options.add_experimental_option('prefs', prefs)
    return chrome_options

def dir_cleaner(DIR):
    for filename in os.listdir(DIR):
        file_path = os.path.join(DIR, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as e:
            print('Failed to delete %s. Reason: %s' % (file_path, e))

def upload_latest_data(url, existing_dates):
    dir_cleaner(DOWNLOAD_DIRECTORY)
    print("Cleaned Download Directory!")

    chrome_options = configure_chrome_options()
    driver = webdriver.Chrome(service=Service(executable_path="/usr/lib/chromium-browser/chromedriver"), options=chrome_options)

    try:
        driver.get(url)
        time.sleep(2)  # Wait for page to load
        
        downloaded_files = []
        button_number = 1

        # while True:
        # try:
        file_pocket = driver.find_element(By.ID, 'fileList')
        file_links = file_pocket.find_elements(By.TAG_NAME, 'li')

        for file_link in file_links:
            print("------>", file_link.text)
            if file_link.text[:10] not in existing_dates:
                file_link.click()
                time.sleep(1)
                if not os.path.isfile(os.path.join(DOWNLOAD_DIRECTORY, file_link.text)):
                    print(os.listdir(DOWNLOAD_DIRECTORY))
                    while any(fname.endswith(".crdownload") for fname in os.listdir(DOWNLOAD_DIRECTORY)):
                        time.sleep(1)
                        print("slept------")

                filename = file_link.text
                if 'stocks' in filename:
                    s3_client.upload_file(Filename=os.path.join(DOWNLOAD_DIRECTORY, file_link.text),
                                          Bucket='stockproj',
                                          Key=f'stockdb/stocks/Daily/{filename}')
                    os.remove(os.path.join(DOWNLOAD_DIRECTORY, file_link.text))
                    print(f"uploaded {filename}")
                if 'options' in filename:
                    s3_client.upload_file(Filename=os.path.join(DOWNLOAD_DIRECTORY, file_link.text),
                                          Bucket='stockproj',
                                          Key=f'stockdb/options/{filename}')
                    os.remove(os.path.join(DOWNLOAD_DIRECTORY, file_link.text))
                    print(f"uploaded {filename}")
        # except Exception as e:
        #     logging.error(f"Error occurred: {e}")
        #     break

    finally:
        driver.quit()

    return downloaded_files

def scraper_main():
    
    base_kwargs_stocks      = dict(Bucket='stockproj', Prefix='stockdb/stocks/Daily')
    base_kwargs_options     = dict(Bucket='stockproj', Prefix='stockdb/options')
    existing_files_stock    = list_s3_objs(s3_client, base_kwargs_stocks)
    existing_files_options  = list_s3_objs(s3_client, base_kwargs_options)
    existing_dates_stock    = [filename[:10] for filename in existing_files_stock]
    existing_dates_options  = [filename[:10] for filename in existing_files_options]

    existing_dates = list(set(existing_dates_stock).intersection(existing_dates_options))

    if not os.path.exists(DOWNLOAD_DIRECTORY):    os.makedirs(DOWNLOAD_DIRECTORY)

    logging.info("Downloading from subscription URL...")
    downloaded_files_subscription = upload_latest_data(SUBSCRIPTION_URL, existing_dates)
    logging.info(f"Downloaded files from subscription: {downloaded_files_subscription}")

    # logging.info("Downloading from market URL...")
    # downloaded_files_market = upload_latest_data(MARKET_URL, existing_dates)
    # logging.info(f"Downloaded files from market: {downloaded_files_market}")

if __name__ == "__main__":
    main()
