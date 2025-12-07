from django.urls import path
from . import views

app_name = 'social_auths'

urlpatterns = [
  path('signin/', views.signin, name='signin'),
  path('signup/', views.signup, name='signup'),
  path('admin/', views.admin, name='admin'),
  path('admin/admin_dashboard/', views.admin_user, name='admin_user'),
  path('admin/users', views.user_control, name='user_control'),
  path('admin/users/<int:user_id>', views.user_info, name='user_info'),
  path('admin/users/save', views.userinfo_saver, name='userinfo_saver')
]