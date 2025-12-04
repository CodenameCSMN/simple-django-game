from django.shortcuts import render
from django.http import StreamingHttpResponse, JsonResponse, FileResponse
from .clases import Juego, RUTA_RECURSOS
import time
import os

juegos_activos = {}

def index(request):
    if not request.session.session_key:
        request.session.create()
    return render(request, 'core/index.html')

def gen(session_id):
    """Generador de frames específico para UN usuario"""
    while True:
        juego = juegos_activos.get(session_id)
        if not juego:
            break

        frame_bytes = juego.obtener_frame()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n\r\n')

        time.sleep(0.033)

def video_feed(request):
    session_id = request.session.session_key
    if not session_id:
        #Forzar creaciOn de sesion si no existe
        request.session.create()
        session_id = request.session.session_key

    #REINICIO AUTOMATICO (F5)
    juegos_activos[session_id] = Juego()

    return StreamingHttpResponse(gen(session_id),
                                 content_type='multipart/x-mixed-replace; boundary=frame')

def input_juego(request):
    session_id = request.session.session_key
    tecla = request.GET.get('tecla', None)

    juego = juegos_activos.get(session_id)

    if juego and tecla:
        if tecla == 'r':
            juegos_activos[session_id] = Juego()
        else:
            juego.input_tecla(tecla)

        return JsonResponse({'status': 'ok', 'tecla': tecla})

    return JsonResponse({'status': 'error'}, status=400)

def obtener_musica(request):
    ruta_mp3 = os.path.join(RUTA_RECURSOS, 'musica.mp3')

    if os.path.exists(ruta_mp3):
        return FileResponse(open(ruta_mp3, 'rb'), content_type='audio/mpeg')
    else:
        return JsonResponse({'error': 'Archivo de musica no encontrado'}, status=404)