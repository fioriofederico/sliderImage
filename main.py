import sys
import os
import random
import time
import pygame
from PIL import Image, ImageFilter
from PyQt5.QtWidgets import QApplication, QFileDialog

# === UTILS PER PYINSTALLER ===
def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


# === CONFIGURAZIONE ===
TEMPO_MOSTRA = 3     # secondi per ogni immagine
FPS = 60
INTERVALLO_SCAN = 5  # ogni quanti secondi controllare nuove immagini
TEMPLATE_PATH = resource_path("template.png")  # <-- metti qui il percorso del tuo template PNG

# coordinate e dimensioni del rettangolo dentro il template
RECT_X = 161
RECT_Y = 464
RECT_W = 3200
RECT_H = 1877


# === FUNZIONI UTILI ===
def scegli_cartella():
    app = QApplication(sys.argv)
    cartella = QFileDialog.getExistingDirectory(None, "Seleziona la cartella delle immagini")
    app.exit()
    return cartella if cartella else None


def carica_immagini(cartella, viste):
    nuove = []
    for file in sorted(os.listdir(cartella)):
        if file.lower().endswith((".webp", ".png", ".jpg", ".jpeg", ".bmp", ".gif")):
            path = os.path.join(cartella, file)
            if path not in viste:
                try:
                    img = Image.open(path).convert("RGB")
                    nuove.append((path, img.copy()))
                    viste.add(path)
                except Exception as e:
                    print(f"Errore con {path}: {e}")
    return nuove


def componi_con_template(pil_image, screen_size):
    """Inserisce l'immagine dentro il template con blur di riempimento."""

    # Carica il template
    template = Image.open(TEMPLATE_PATH).convert("RGB")

    # --- CREAZIONE BACKGROUND BLUR ---
    # immagine ridimensionata a coprire il rettangolo
    bg = pil_image.copy()
    bg = bg.resize((RECT_W, RECT_H), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(40))

    # --- FOREGROUND (foto proporzionata e centrata) ---
    fg = pil_image.copy()
    fg.thumbnail((RECT_W, RECT_H), Image.LANCZOS)
    offset_x = (RECT_W - fg.width) // 2
    offset_y = (RECT_H - fg.height) // 2

    # --- COMPOSIZIONE NEL RETTANGOLO ---
    composizione = template.copy()
    # incolla blur come base
    composizione.paste(bg, (RECT_X, RECT_Y))
    # incolla immagine sopra centrata
    composizione.paste(fg, (RECT_X + offset_x, RECT_Y + offset_y))

    # ridimensiona tutto allo schermo
    composizione = composizione.resize(screen_size, Image.LANCZOS)

    return pygame_image_from_pil(composizione, screen_size)


def pygame_image_from_pil(pil_image, screen_size):
    pil_image = pil_image.convert("RGB")
    mode = pil_image.mode
    size = pil_image.size
    data = pil_image.tobytes()
    return pygame.image.fromstring(data, size, mode)


def effetto_dissolvenza(screen, composizione, tempo, clock):
    for alpha in range(0, 256, 10):
        screen.fill((0, 0, 0))
        temp = composizione.copy()
        temp.set_alpha(alpha)
        screen.blit(temp, (screen.get_width() // 2 - temp.get_width() // 2,
                           screen.get_height() // 2 - temp.get_height() // 2))
        pygame.display.flip()
        clock.tick(FPS)
    pygame.time.wait(int(tempo * 1000))


def effetto_zoom(screen, composizione, tempo, clock):
    w, h = composizione.get_size()
    for scale in range(90, 110, 2):
        screen.fill((0, 0, 0))
        new_size = (w * scale // 100, h * scale // 100)
        zoomed = pygame.transform.smoothscale(composizione, new_size)
        screen.blit(zoomed, (screen.get_width() // 2 - new_size[0] // 2,
                             screen.get_height() // 2 - new_size[1] // 2))
        pygame.display.flip()
        clock.tick(FPS)
    pygame.time.wait(int(tempo * 1000))


def effetto_rotazione(screen, composizione, tempo, clock):
    for angle in range(0, 361, 10):
        screen.fill((0, 0, 0))
        rotated = pygame.transform.rotate(composizione, angle)
        rect = rotated.get_rect(center=(screen.get_width() // 2, screen.get_height() // 2))
        screen.blit(rotated, rect)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.time.wait(int(tempo * 1000))


# === MAIN ===
def slideshow(cartella):
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    clock = pygame.time.Clock()

    viste = set()
    immagini = []
    ultimo_scan = 0

    running = True
    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE or event.key == pygame.K_q:
                        running = False

            if time.time() - ultimo_scan > INTERVALLO_SCAN:
                nuove = carica_immagini(cartella, viste)
                immagini.extend([img for _, img in nuove])
                ultimo_scan = time.time()

            if immagini:
                img = immagini.pop(0)
                composizione = componi_con_template(img, screen.get_size())
                effetto = random.choice([effetto_dissolvenza, effetto_zoom, effetto_rotazione])
                effetto(screen, composizione, TEMPO_MOSTRA, clock)
            else:
                pygame.time.wait(500)

    except KeyboardInterrupt:
        print("\n⏹️ Slideshow interrotto manualmente.")
    finally:
        pygame.quit()


if __name__ == "__main__":
    cartella = scegli_cartella()
    if cartella:
        slideshow(cartella)
    else:
        print("❌ Nessuna cartella selezionata. Uscita.")
