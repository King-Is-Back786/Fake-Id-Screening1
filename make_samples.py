from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from engine import check

def font(n):
    for p in ("DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "cour.ttf"):
        try: return ImageFont.truetype(p, n)
        except OSError: pass
    return ImageFont.load_default(n)

def make(file, number, expiry, fake_dob=None, software=None):
    dob = "000115"
    b = f"{number:<9}".replace(" ", "<")
    l2 = b + check(b) + "IND" + dob + check(dob) + "F" + expiry + check(expiry)
    if fake_dob: l2 = l2[:13] + fake_dob + l2[19:]
    img = Image.new("RGB", (1200, 750), "white"); d = ImageDraw.Draw(img)
    d.text((50, 50), "SPECIMEN PASSPORT - DEMO ONLY", "black", font(40))
    d.text((50, 580), "P<INDSHARMA<<ASHA".ljust(44, "<"), "black", font(40))
    d.text((50, 650), l2.ljust(44, "<"), "black", font(40))
    info = PngImagePlugin.PngInfo()
    if software: info.add_text("Software", software)
    img.save(file, pnginfo=info)

make("genuine.png", "K7654321", "320101")
make("altered_dob.png", "K7654321", "320101", fake_dob="050115", software="Adobe Photoshop")
make("stolen_expired.png", "X1234567", "200101")
