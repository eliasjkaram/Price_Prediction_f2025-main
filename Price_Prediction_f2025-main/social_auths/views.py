from django.shortcuts import render, redirect
# from django.contrib.auth.models import User
from .models import CustomUser
from django.contrib.auth import authenticate, login
from django.contrib.auth.hashers import make_password
from . import forms
from django.contrib.auth import get_user_model
from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_protect
from .Config.util import admin_authenticate, site_authenticate
from django.contrib.auth.decorators import login_required

User = get_user_model()

def admin(request):
    if request.method == 'POST':
        username = request.POST.getlist('username')[0]
        pwd = request.POST.getlist('pwd')[0]

        # is_login = admin_authenticate({"username": username, "password": pwd})
        user = authenticate(request, username = username, password = pwd)
        # print(CustomUser._meta.fields)
        # print(is_login)
        print(user)
        if user is not None:
            if user.is_superuser:
        # if is_login:
            # return redirect(reverse('social_auths:admin_user'))
                login(request, user)
                return JsonResponse({'is_login': True}, status=200)

    return render(request, 'admin_login.html')

@login_required
def admin_user(request):
    return render(request, 'layouts/admin_layout.html')

@login_required
def user_control(request):
    users = CustomUser.objects.all()

    return render(request, 'admin.html', {'users': users})

@login_required
def user_info(request, user_id):
    print(user_id)
    user = CustomUser.objects.filter(id=user_id).values()[0]
    print(user['username'])
    return render(request, 'admin_users.html', {'user': user})

@login_required
def userinfo_saver(request):
    if request.method == 'POST':
        username = request.POST.getlist('username')[0]
        allowed = request.POST.getlist('allowed')[0]
        firstname = request.POST.getlist('firstname')[0]
        lastname = request.POST.getlist('lastname')[0]
        email = request.POST.getlist('email')[0]
        active = request.POST.getlist('active')[0]
        staff = request.POST.getlist('staff')[0]
        superuser = request.POST.getlist('superuser')[0]

        def bool_getter(value):
            match value:
                case 'true': return True
                case 'false': return False
                
        user = CustomUser.objects.get(email=email)
        user.username = username
        user.is_allowed = bool_getter(allowed)
        user.first_name = firstname
        user.last_name = lastname
        user.email = email
        user.is_active = bool_getter(active)
        user.is_staff = bool_getter(staff)
        user.is_superuser = bool_getter(superuser)

        user.save()

        return JsonResponse({'saved': True}, status=200)

def signin(request):
    if request.method == 'POST':
        form = forms.SigninForm(request.POST)
        # print("-->", form)
        if form.is_valid():
            username = form.cleaned_data['email']
            password = form.cleaned_data['password']
            print("user info: ", username, password)
            user = authenticate(request, username = username, password = password)
            # print(user_, type(user_))
            # is_login, user = site_authenticate({"username": username, "password": password})
            # print(user, type(user))
            if user is not None:
                print("I login now")
                if user.is_allowed is False:
                    return JsonResponse({'error_message': 'You are not allowed yet.'}, status=400)
                login(request, user)
                return JsonResponse({'redirect_url': reverse('prediction:home')})
            else:
                return JsonResponse({'error_message': 'Invalid username or password.'}, status=400)
        else:
            errors = {field: form.errors[field][0] for field in form.errors}
            return JsonResponse({'error_message': errors}, status=400)
    else:
        form = forms.SigninForm()
    return render(request, 'signin.html', {'form': forms.SigninForm, 'is_signup_page': False})

@csrf_protect
def signup(request):
  if request.method == 'POST':
    form = forms.SignupForm(request.POST)
    if form.is_valid():
      username = form.cleaned_data['email']
      password = form.cleaned_data['password']
      print("users-->", CustomUser.objects.all())
      User.objects.create(username=username, email=username, password=make_password(password))
      return redirect('social_auths:signin')
    return render(request, 'signup.html', {'form': form, 'is_signup_page': True})    
  return render(request, 'signup.html', { 'form': forms.SignupForm, 'is_signup_page': True })

