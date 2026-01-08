from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('chats/', views.chat_list, name='chat_list'),
    path('chats/new/', views.new_chat, name='new_chat'),
    path('chats/<int:chat_id>/', views.chat_detail, name='chat_detail'),
    path('chats/<int:chat_id>/send/', views.send_message, name='send_message'),
    path('chats/<int:chat_id>/delete/', views.delete_chat, name='delete_chat'),
] 