from ..models import CustomUser
from django.contrib.auth.hashers import make_password, check_password
from typing import Dict

def admin_authenticate(user_login: Dict):
    users = CustomUser.objects.all()

    for user in users:
        if user.username == user_login['username'] and check_password(user_login['password'], user.password):
            if user.is_superuser:
                return True
    
    return False

def site_authenticate(user_login: Dict):
    users = CustomUser.objects.all()

    for user in users:
        if user.username == user_login['username'] and check_password(user_login['password'], user.password):
            return [True, user]
    
    return [False, '']
    