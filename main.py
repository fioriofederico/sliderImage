import pygame
import os
import random
import time
import sys
import math
import threading
import queue
from collections import deque
from PyQt5.QtWidgets import QApplication, QFileDialog
from PIL import Image, ImageFilter, ImageOps


# === UTILS PER PYINSTALLER ===
def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


# === CONFIGURAZIONE TEMPLATE ===
TEMPLATE_FILE = resource_path("template.png")
RECT_X, RECT_Y = 76, 221
RECT_W, RECT_H = 1535, 903

TEMPO_MOSTRA = 6
FPS = 60
INTERVALLO_SCAN = 5
CROCE_INTERVALLO = 120  # ogni 120 secondi evento 2x2


# ---------------------- UTILI ----------------------
def crea_slide_con_template(img: Image.Image) -> Image.Image:
    """Inserisce l'immagine nel template (PIL) con sfondo blur.
       Restituisce una PIL 'finale' NON ridimensionata allo schermo."""
    template = Image.open(TEMPLATE_FILE).convert("RGBA")

    # sfondo blur nel riquadro
    blur_bg = img.copy().resize((RECT_W, RECT_H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(30))

    # immagine adattata nel riquadro mantenendo proporzioni
    fit = img.copy()
    fit.thumbnail((RECT_W, RECT_H), Image.LANCZOS)

    # composizione riquadro
    canvas = Image.new("RGBA", (RECT_W, RECT_H))
    canvas.paste(blur_bg, (0, 0))
    pos_x = (RECT_W - fit.width) // 2
    pos_y = (RECT_H - fit.height) // 2
    canvas.paste(fit, (pos_x, pos_y), fit)

    # incolla nel template
    template.paste(canvas, (RECT_X, RECT_Y), canvas)
    return template


def pil_to_surface_fit(pil_image: Image.Image, screen_size) -> pygame.Surface:
    """Converte PIL -> Surface adattando l'immagine allo schermo
       MANTENENDO le proporzioni (senza stirare)."""
    sw, sh = screen_size
    img = pil_image.copy().convert("RGBA")

    # Adatta l'immagine dentro lo schermo mantenendo l'aspect ratio (ImageOps.contain)
    img = ImageOps.contain(img, (sw, sh), Image.LANCZOS)

    mode = img.mode
    size = img.size
    data = img.tobytes()
    surf = pygame.image.fromstring(data, size, mode).convert_alpha()
    return surf


def center(screen, surface):
    return surface.get_rect(center=(screen.get_width() // 2, screen.get_height() // 2))


# ---------------------- THREAD LOADER ----------------------
def image_loader(cartella, out_queue: queue.Queue, stop_event: threading.Event):
    """Thread: scandisce la cartella, elabora con template e mette PIL pronte in coda."""
    viste = set()
    while not stop_event.is_set():
        try:
            files = sorted(os.listdir(cartella))
        except Exception as e:
            print(f"Errore lettura cartella: {e}")
            time.sleep(INTERVALLO_SCAN)
            continue

        for file in files:
            if stop_event.is_set():
                break
            if file.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp")):
                path = os.path.join(cartella, file)
                if path not in viste:
                    try:
                        img = Image.open(path).convert("RGBA")
                        final_pil = crea_slide_con_template(img)
                        out_queue.put(final_pil)  # metto PIL, non Surface (così il main adatta allo schermo reale)
                        viste.add(path)
                    except Exception as e:
                        print(f"Errore con {path}: {e}")

        # pausa leggera per non saturare
        for _ in range(INTERVALLO_SCAN * 10):
            if stop_event.is_set():
                break
            time.sleep(0.1)


# ---------------------- EFFETTI (frame-based, non bloccanti) ----------------------
def effetto_dissolvenza(screen, surf, tempo, clock):
    rect = center(screen, surf)
    start = time.time()
    while time.time() - start < tempo:
        alpha = int(((time.time() - start) / tempo) * 255)
        if alpha > 255:
            alpha = 255
        screen.fill((0, 0, 0))
        temp = surf.copy()
        temp.set_alpha(alpha)
        screen.blit(temp, rect)
        draw_close_button(screen)
        pygame.display.flip()
        clock.tick(FPS)


def effetto_zoom(screen, surf, tempo, clock):
    cx, cy = screen.get_width() // 2, screen.get_height() // 2
    w, h = surf.get_size()
    start = time.time()
    while time.time() - start < tempo:
        t = (time.time() - start) / tempo
        scale = 1.0 + 0.12 * t
        zoomed = pygame.transform.smoothscale(surf, (int(w * scale), int(h * scale)))
        rect = zoomed.get_rect(center=(cx, cy))
        screen.fill((0, 0, 0))
        screen.blit(zoomed, rect)
        draw_close_button(screen)
        pygame.display.flip()
        clock.tick(FPS)


def effetto_slide_verticale(screen, surf, tempo, clock):
    cx, cy = screen.get_width() // 2, screen.get_height() // 2
    target = surf.get_rect(center=(cx, cy))
    start_y = -target.height
    steps = max(1, int(FPS * tempo))
    for i in range(steps):
        y = int(start_y + (target.top - start_y) * (i / steps))
        rect = target.copy()
        rect.top = y
        screen.fill((0, 0, 0))
        screen.blit(surf, rect)
        draw_close_button(screen)
        pygame.display.flip()
        clock.tick(FPS)


def effetto_rotazione(screen, surf, tempo, clock):
    cx, cy = screen.get_width() // 2, screen.get_height() // 2
    steps = max(1, int(FPS * tempo))
    for i in range(steps):
        angle = int(360 * (i / steps))
        rotated = pygame.transform.rotate(surf, angle)
        rect = rotated.get_rect(center=(cx, cy))
        screen.fill((0, 0, 0))
        screen.blit(rotated, rect)
        draw_close_button(screen)
        pygame.display.flip()
        clock.tick(FPS)


# ---------------------- BOTTONE DI CHIUSURA ----------------------
close_rect = pygame.Rect(0, 0, 60, 40)

def draw_close_button(screen):
    mx, my = pygame.mouse.get_pos()
    sw, sh = screen.get_size()
    close_rect.topleft = (sw - 60, 0)
    # appare solo se passi sull'angolo alto destro
    if mx > sw - 80 and my < 60:
        s = pygame.Surface((close_rect.width, close_rect.height), pygame.SRCALPHA)
        s.fill((0, 0, 0, 140))  # semi-trasparente
        screen.blit(s, close_rect.topleft)
        font = pygame.font.SysFont("Arial", 24, bold=True)
        text = font.render("X", True, (255, 80, 80))
        screen.blit(text, text.get_rect(center=close_rect.center))

def check_close_event(event):
    return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and close_rect.collidepoint(event.pos)


# ---------------------- SLIDESHOW ----------------------
def slideshow(cartella):
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)  # usa risoluzione nativa
    clock = pygame.time.Clock()
    pygame.mouse.set_visible(True)

    # coda immagini (PIL) dal loader + cache ciclica (Surface) per loop infinito
    pil_queue = queue.Queue(maxsize=30)
    cache = deque()   # conterrà Surface già adattate allo schermo
    idx = 0           # indice per ciclo infinito sulla cache

    stop_event = threading.Event()
    loader = threading.Thread(target=image_loader, args=(cartella, pil_queue, stop_event), daemon=True)
    loader.start()

    effetti = [effetto_dissolvenza, effetto_zoom, effetto_rotazione, effetto_slide_verticale]

    running = True
    try:
        while running:
            # eventi
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                if check_close_event(event):
                    running = False
                if event.type == pygame.VIDEORESIZE:
                    # se mai usassi finestra non full, riconverti le surface al nuovo size
                    new_size = screen.get_size()
                    cache = deque(pil_to_surface_fit(pil, new_size) for pil in (Image.open(TEMPLATE_FILE),))  # placeholder

            # consuma nuove PIL dalla coda e converte in Surface dimensionata allo schermo
            while not pil_queue.empty():
                try:
                    pil_img = pil_queue.get_nowait()
                except queue.Empty:
                    break
                surf = pil_to_surface_fit(pil_img, screen.get_size())
                cache.append(surf)

            # LOOP INFINITO: se non ci sono nuove immagini, cicla la cache
            if cache:
                # scegli prossima surface dalla cache
                surf = cache[idx % len(cache)]
                idx += 1
                effetto = random.choice(effetti)
                effetto(screen, surf, TEMPO_MOSTRA, clock)
            else:
                # nessuna immagine ancora pronta
                screen.fill((0, 0, 0))
                draw_close_button(screen)
                pygame.display.flip()
                clock.tick(30)

    finally:
        stop_event.set()
        pygame.quit()


# ---------------------- AVVIO ----------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    folder = QFileDialog.getExistingDirectory(None, "Seleziona la cartella delle immagini")
    app.exit()
    if folder:
        slideshow(folder)
    else:
        print("❌ Nessuna cartella selezionata.")
