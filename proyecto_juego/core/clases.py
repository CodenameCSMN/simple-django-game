import cv2
import numpy as np
import time
import math
import random
import os

#Rutas absolutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_RECURSOS = os.path.join(BASE_DIR, 'recursos')

#Clase: Pared
class Pared:
    def __init__(self, x1, y1, x2, y2):
        self.punto1 = (x1, y1)
        self.punto2 = (x2, y2)
        self.color = (0, 0, 0)
        self.grosor = 3

    def dibujar(self, imagen):
        cv2.line(imagen, self.punto1, self.punto2, self.color, self.grosor)

    def colisiona_con_circulo(self, centro, radio):
        x, y = centro
        x1, y1 = self.punto1
        x2, y2 = self.punto2
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(x - x1, y - y1) <= radio
        t = max(0, min(1, ((x - x1)*dx + (y - y1)*dy) / (dx**2 + dy**2)))
        px, py = x1 + t * dx, y1 + t * dy
        return math.hypot(x - px, y - py) <= radio

#Clase: Personaje
class Personaje:
    def __init__(self, x, y, radio=15):
        self.x = x
        self.y = y
        self.radio = radio
        self.vel = 17
        self.color = (255, 0, 0)
        self.poder_activo = False
        self.tiempo_poder = 0
        self.imagen = self.cargar_imagen("character.png", radio * 2)

    def cargar_imagen(self, archivo, size):
        path = os.path.join(RUTA_RECURSOS, archivo)
        try:
            img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if img is not None:
                return cv2.resize(img, (size, size))
        except Exception:
            pass
        return None

    def dibujar(self, img):
        # Aca le dibujamos un aura alrededor cuando agarra el poder
        if self.poder_activo:
            #aura cian brillante
            cv2.circle(img, (self.x, self.y), self.radio+8, (255, 255, 0), 3)

        if self.imagen is not None and self.imagen.shape[2] == 4:
            x1, y1 = self.x - self.radio, self.y - self.radio
            h, w = self.imagen.shape[:2]
            if y1 >= 0 and x1 >= 0 and y1+h <= img.shape[0] and x1+w <= img.shape[1]:
                alpha = self.imagen[:, :, 3] / 255.0
                for c in range(3):
                    img[y1:y1+h, x1:x1+w, c] = \
                        img[y1:y1+h, x1:x1+w, c] * (1 - alpha) + self.imagen[:, :, c] * alpha
            else:
                cv2.circle(img, (self.x, self.y), self.radio, self.color, -1)
        else:
            cv2.circle(img, (self.x, self.y), self.radio, self.color, -1)

    def mover(self, dx, dy, paredes):
        nx, ny = self.x + dx * self.vel, self.y + dy * self.vel

        #Limites del mapa
        if nx < 0 or nx > 600 or ny < 0 or ny > 400:
            return

        #Si el poder esta activo, ignoramos las paredes
        if not self.poder_activo:
            for p in paredes:
                if p.colisiona_con_circulo((nx, ny), self.radio):
                    return

        self.x, self.y = nx, ny

    def activar_poder(self, duracion):
        self.poder_activo = True
        self.tiempo_poder = time.time() + duracion

    def actualizar_poder(self):
        if self.poder_activo and time.time() > self.tiempo_poder:
            self.poder_activo = False

#Clase: Estrella
class Estrella:
    def __init__(self, x, y, radio=10):
        self.x = x
        self.y = y
        self.radio = radio
        self.activa = True
        self.color = (0, 255, 255) #Amarillo
        self.imagen = self.cargar_imagen("star.png", radio * 2)

    def cargar_imagen(self, archivo, size):
        path = os.path.join(RUTA_RECURSOS, archivo)
        try:
            img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if img is not None:
                return cv2.resize(img, (size, size))
        except Exception:
            pass
        return None

    def dibujar(self, img):
        if not self.activa:
            return
        if self.imagen is not None and self.imagen.shape[2] == 4:
            x1, y1 = self.x - self.radio, self.y - self.radio
            h, w = self.imagen.shape[:2]
            alpha = self.imagen[:, :, 3] / 255.0
            for c in range(3):
                img[y1:y1+h, x1:x1+w, c] = \
                    img[y1:y1+h, x1:x1+w, c] * (1 - alpha) + self.imagen[:, :, c] * alpha
        else:
            cv2.circle(img, (self.x, self.y), self.radio, self.color, -1)

    def recoger(self, personaje):
        dist = math.hypot(self.x - personaje.x, self.y - personaje.y)
        if self.activa and dist <= (self.radio + personaje.radio):
            self.activa = False
            return True
        return False

#Clase: ItemPoder
class ItemPoder:
    def __init__(self, x, y, radio=10):
        self.x = x
        self.y = y
        self.radio = radio
        self.activa = True
        self.color = (255, 0, 255) #Magenta/Morado

    def dibujar(self, img):
        if not self.activa:
            return
        #Dibujamos un circulo magico purpura
        cv2.circle(img, (self.x, self.y), self.radio, self.color, -1)
        cv2.circle(img, (self.x, self.y), self.radio + 2, (255, 255, 255), 1)

    def recoger(self, personaje):
        dist = math.hypot(self.x - personaje.x, self.y - personaje.y)
        if self.activa and dist <= (self.radio + personaje.radio):
            self.activa = False
            return True
        return False

#Clase: Juego
class Juego:
    def __init__(self):
        self.ancho, self.alto = 600, 400
        self.personaje = Personaje(50, 50)
        self.nivel_actual = 1
        self.item_poder = None #Inicializamos variable
        self.cargar_nivel(self.nivel_actual)
        self.fondo = self.cargar_fondo("background.png")

    def cargar_fondo(self, ruta):
        path = os.path.join(RUTA_RECURSOS, ruta)
        img = cv2.imread(path)
        if img is not None:
            return cv2.resize(img, (self.ancho, self.alto))
        return np.ones((self.alto, self.ancho, 3), dtype=np.uint8) * 200

    def cargar_nivel(self, nivel):
        self.paredes = []
        self.personaje.x = 50
        self.personaje.y = 50
        self.personaje.poder_activo = False #Resetear poder al cambiar nivel

        if nivel == 1:
            #NIVEL 1: Laberinto
            self.paredes.append(Pared(10, 10, 590, 10))
            self.paredes.append(Pared(10, 390, 590, 390))
            self.paredes.append(Pared(10, 10, 10, 390))
            self.paredes.append(Pared(590, 10, 590, 390))
            #Obstaculos
            self.paredes.append(Pared(150, 10, 150, 300))
            self.paredes.append(Pared(150, 300, 400, 300))
            self.paredes.append(Pared(400, 300, 400, 100))

            #La meta
            self.estrella = Estrella(500, 350)

            #El item de poder (Orbe Morado)
            #Lo ponemos cerca del inicio para que puedas probar atravesar la pared 150
            self.item_poder = ItemPoder(100, 200)

        elif nivel == 2:
            #NIVEL 2: Zig Zag
            self.paredes.append(Pared(10, 10, 590, 10))
            self.paredes.append(Pared(10, 390, 590, 390))
            self.paredes.append(Pared(10, 10, 10, 390))
            self.paredes.append(Pared(590, 10, 590, 390))
            #Obstaculos zig zag
            self.paredes.append(Pared(100, 10, 100, 300))
            self.paredes.append(Pared(200, 390, 200, 100))
            self.paredes.append(Pared(300, 10, 300, 300))
            self.paredes.append(Pared(400, 390, 400, 100))
            self.paredes.append(Pared(500, 10, 500, 300))

            #Meta dificil
            self.estrella = Estrella(550, 50)

            #Item de poder
            self.item_poder = ItemPoder(50, 200)

        elif nivel > 2:
            self.nivel_actual = 1
            self.cargar_nivel(1)

    def dibujar(self):
        img = self.fondo.copy()

        #UI
        cv2.putText(img, f"NIVEL: {self.nivel_actual}", (250, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        #Dibujar elementos
        for p in self.paredes:
            p.dibujar(img)

        if self.item_poder:
            self.item_poder.dibujar(img)

        self.estrella.dibujar(img)
        self.personaje.dibujar(img)

        #UI Poder
        if self.personaje.poder_activo:
            t_rest = self.personaje.tiempo_poder - time.time()
            #Texto parpadeante o de color distinto
            cv2.putText(img, f"FANTASMA: {t_rest:.1f}s", (10, 390),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        return img

    def actualizar(self):
        if self.item_poder and self.item_poder.recoger(self.personaje):
            print("¡Poder activado! Puedes atravesar paredes.")
            self.personaje.activar_poder(5.0) #5 segundos de poder

        if self.estrella.recoger(self.personaje):
            print(f"¡Nivel {self.nivel_actual} completado!")
            self.nivel_actual += 1
            self.cargar_nivel(self.nivel_actual)

        self.personaje.actualizar_poder()

    def input_tecla(self, tecla):
        if tecla == 'w':
            self.personaje.mover(0, -1, self.paredes)
        elif tecla == 's':
            self.personaje.mover(0, 1, self.paredes)
        elif tecla == 'a':
            self.personaje.mover(-1, 0, self.paredes)
        elif tecla == 'd':
            self.personaje.mover(1, 0, self.paredes)

    def obtener_frame(self):
        self.actualizar()
        frame = self.dibujar()
        _, jpeg = cv2.imencode('.jpg', frame)
        return jpeg.tobytes()