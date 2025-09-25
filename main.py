import pygame
import os
import random
import time
import sys
import math
from PyQt5.QtWidgets import QApplication, QFileDialog
from PIL import Image, ImageFilter

# === CONFIGURAZIONE TEMPLATE ===
TEMPLATE_FILE = "template.png"
RECT_X, RECT_Y = 76, 221
RECT_W, RECT_H = 1535, 903

TEMPO_MOSTRA = 6
FPS = 60
INTERVALLO_SCAN = 5
CROCE_INTERVALLO = 120  # ogni 120 secondi evento 2x2

# ---------------------- UTILI ----------------------
def carica_immagini(cartella, catalogo):
    """Carica nuove immagini nel catalogo."""
    added = 0
    for file in sorted(os.listdir(cartella)):
        if file.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp")):
            path = os.path.join(cartella, file)
            if path not in catalogo:
                try:
                    img = Image.open(path).convert("RGBA")
                    catalogo[path] = img.copy()
                    added += 1
                except Exception as e:
                    print(f"Errore con {path}: {e}")
    return added

def crea_slide_con_template(img):
    """Inserisce l'immagine nel riquadro del template con sfondo blur."""
    template = Image.open(TEMPLATE_FILE).convert("RGBA")
    blur_bg = img.copy().resize((RECT_W, RECT_H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(30))
    fit = img.copy()
    fit.thumbnail((RECT_W, RECT_H), Image.LANCZOS)
    canvas = Image.new("RGBA", (RECT_W, RECT_H))
    canvas.paste(blur_bg, (0, 0))
    pos_x = (RECT_W - fit.width) // 2
    pos_y = (RECT_H - fit.height) // 2
    canvas.paste(fit, (pos_x, pos_y), fit)
    template.paste(canvas, (RECT_X, RECT_Y), canvas)
    return template

def pygame_image_from_pil(pil_image, target_size):
    img = pil_image.copy()
    img.thumbnail(target_size, Image.LANCZOS)
    mode = img.mode
    size = img.size
    data = img.tobytes()
    return pygame.image.fromstring(data, size, mode)

# ---------------------- UTILI ANIMAZIONE ----------------------
def center(screen, surface):
    return surface.get_rect(center=(screen.get_width()//2, screen.get_height()//2))

def t_ease_in_out(t):
    return t*t*(3 - 2*t)

# ---------------------- EFFETTI ----------------------
def effetto_dissolvenza(screen, surf, tempo, clock):
    rect = center(screen, surf)
    for alpha in range(0, 256, 10):
        screen.fill((0, 0, 0))
        temp = surf.copy()
        temp.set_alpha(alpha)
        screen.blit(temp, rect)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.time.wait(int(tempo*1000))

def effetto_zoom(screen, surf, tempo, clock):
    cx, cy = screen.get_width()//2, screen.get_height()//2
    w, h = surf.get_size()
    for scale in range(80, 115, 3):
        zoomed = pygame.transform.smoothscale(surf, (w*scale//100, h*scale//100))
        rect = zoomed.get_rect(center=(cx, cy))
        screen.fill((0,0,0))
        screen.blit(zoomed, rect)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.time.wait(int(tempo*1000))

def effetto_slide_verticale(screen, surf, tempo, clock):
    """Immagine che scorre dall'alto al centro, sempre centrata."""
    cx, cy = screen.get_width()//2, screen.get_height()//2
    target_rect = surf.get_rect(center=(cx, cy))
    start_y = -target_rect.height
    for y in range(start_y, target_rect.top+1, 20):
        rect = target_rect.copy()
        rect.top = y
        screen.fill((0,0,0))
        screen.blit(surf, rect)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.time.wait(int(tempo*1000))

def effetto_rotazione(screen, surf, tempo, clock):
    cx, cy = screen.get_width()//2, screen.get_height()//2
    for angle in range(0, 361, 12):
        rotated = pygame.transform.rotate(surf, angle)
        rect = rotated.get_rect(center=(cx, cy))
        screen.fill((0,0,0))
        screen.blit(rotated, rect)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.time.wait(int(tempo*1000))

def effetto_glitch(screen, surf, tempo, clock):
    base = surf.copy()
    rect = center(screen, base)
    w, h = base.get_size()
    screen.fill((0,0,0))
    screen.blit(base, rect)
    for _ in range(6):
        y = random.randint(0, h-30)
        hh = random.randint(6, 40)
        slice_rect = pygame.Rect(0, y, w, hh)
        slice_surf = base.subsurface(slice_rect).copy()
        off = random.randint(-40, 40)
        screen.blit(slice_surf, (rect.left + off, rect.top + y))
    pygame.display.flip()
    pygame.time.wait(int(tempo*1000))

def effetto_mosaico_pixel(screen, surf, tempo, clock):
    rect = center(screen, surf)
    w, h = surf.get_size()
    cols, rows = 20, 12
    tile_w, tile_h = w//cols, h//rows
    screen.fill((0,0,0))
    for y in range(rows):
        for x in range(cols):
            area = pygame.Rect(x*tile_w, y*tile_h, tile_w, tile_h)
            part = surf.subsurface(area).copy()
            screen.blit(part, (rect.left + x*tile_w, rect.top + y*tile_h))
        pygame.display.flip()
        clock.tick(120)
    pygame.time.wait(int(tempo*1000))

# ---------------------- CROCE 2x2 ----------------------
def effetto_croce(screen, immagini, clock):
    sw, sh = screen.get_size()
    half_w, half_h = sw//2, sh//2
    quads = [(0,0), (half_w,0), (0,half_h), (half_w,half_h)]
    surfs = []
    for img in immagini:
        final_img = crea_slide_con_template(img)
        s = pygame_image_from_pil(final_img, (half_w, half_h))
        surfs.append(s)

    screen.fill((0,0,0))
    for surf, pos in zip(surfs, quads):
        rect = surf.get_rect(center=(pos[0]+half_w//2, pos[1]+half_h//2))
        screen.blit(surf, rect)
    pygame.display.flip()
    pygame.time.wait(6000)

# ---------------------- SLIDESHOW ----------------------
def slideshow(cartella):
    pygame.init()
    screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN)
    clock = pygame.time.Clock()

    catalogo = {}
    carica_immagini(cartella, catalogo)

    def refill_queue():
        q = list(catalogo.values())
        random.shuffle(q)
        return q

    queue = refill_queue()
    ultimo_scan = time.time()
    ultimo_croce = time.time()

    effetti = [effetto_dissolvenza, effetto_zoom, effetto_slide_verticale,
               effetto_rotazione, effetto_glitch, effetto_mosaico_pixel]

    running = True
    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False

            if time.time() - ultimo_scan > INTERVALLO_SCAN:
                carica_immagini(cartella, catalogo)
                if not queue:
                    queue = refill_queue()
                ultimo_scan = time.time()

            if time.time() - ultimo_croce > CROCE_INTERVALLO and len(catalogo) >= 4:
                imgs = random.sample(list(catalogo.values()), 4)
                effetto_croce(screen, imgs, clock)
                ultimo_croce = time.time()

            if not queue:
                queue = refill_queue()

            img = queue.pop(0)
            final_img = crea_slide_con_template(img)
            surf = pygame_image_from_pil(final_img, screen.get_size())
            effetto = random.choice(effetti)
            effetto(screen, surf, TEMPO_MOSTRA, clock)

    finally:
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
