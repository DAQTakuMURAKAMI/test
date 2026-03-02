from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', auth_views.LoginView.as_view(template_name='mailapp/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('api/generate/', views.api_generate, name='api_generate'),
    path('api/search/sku/', views.api_search_sku, name='api_search_sku'),
    path('api/search/title/', views.api_search_title, name='api_search_title'),
    path('api/search/tag/', views.api_search_tag, name='api_search_tag'),
    path('api/search/ranking/', views.api_search_ranking, name='api_search_ranking'),
    path('api/env-status/', views.api_env_status, name='api_env_status'),
]
