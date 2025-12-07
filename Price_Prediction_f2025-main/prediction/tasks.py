from celery import shared_task
from prediction.scraper.scraper import scraper_main
from Price_Prediction import celery_app

@shared_task()
@celery_app.task()
def daily_scraper():
    scraper_main()