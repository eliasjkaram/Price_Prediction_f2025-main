import os
from celery import Celery
import json
from datetime import datetime

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Price_Prediction.settings')
app = Celery('Price_Prediction')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
tasks = app.tasks.keys()
print("Starting celery works--------", tasks)

# @app.task()
# def debug_task(self):
#     print(f'Request: {self.request!r}')
#     try:
#         f = open('log.json')
#         d = json.load(f)
#         print(d)
#         f.close()
#     except:
#         d = []

#     d.append(str(datetime.now()))
#     with open('log.json', 'w') as f:
#         json.dump(d, f)