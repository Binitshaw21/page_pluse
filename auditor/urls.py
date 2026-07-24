from django.urls import path  # type: ignore[import]

from . import views

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('api/audit', views.audit_url_api, name='audit_api'),
    path('api/history', views.history_api, name='history_api'),
]