from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('video_feed/', views.video_feed, name='video_feed'),
    path('input/', views.input_juego, name='input_juego'),
    path('musica/', views.obtener_musica, name='musica'),
]