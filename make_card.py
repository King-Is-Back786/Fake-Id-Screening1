from PIL import Image, ImageDraw, ImageOps
from make_samples import font

def load(path, size):
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    img.thumbnail(size)
    return img

def card(file, name, number):
    img = Image.new("RGB", (1200, 750), "white")
    d = ImageDraw.Draw(img)
    d.text((50, 40), "SAMPLE ID - DEMO ONLY", "black", font(40))
    img.paste(load("me.jpg", (350, 450)), (50, 150))
    lines = [f"Name: {name}", f"ID Number: {number}",
             "DOB: 15/01/2000", "Valid Until: 01/01/2030"]
    for i, line in enumerate(lines):
        d.text((450, 180 + i * 90), line, "black", font(36))
    img.save(file)

card("card1.png", "Test User", "DEMO12345")
card("card2.png", "Other Person", "DEMO99999")
load("me2.jpg", (600, 600)).save("live.jpg")