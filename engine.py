import io, os, re, json, sqlite3, datetime as dt
import cv2, numpy as np, pytesseract
from PIL import Image, ImageChops
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

DB = "screening.db"
EDITORS = ("photoshop", "gimp", "canva", "paint", "pixlr", "snapseed", "picsart")
DET, REC = "models/yunet.onnx", "models/sface.onnx"

def db():
    c = sqlite3.connect(DB)
    c.execute("create table if not exists log(ts,name,number,score,report,face)")
    c.execute("create table if not exists watchlist(number primary key,reason)")
    c.execute("insert or ignore into watchlist values('X1234567','Reported stolen (demo)')")
    c.commit()
    return c

# ---------- Module 1: OCR ----------
def check(s):
    total = 0
    for i, ch in enumerate(s):
        v = int(ch) if ch.isdigit() else 0 if ch == "<" else ord(ch) - 55
        total += v * (7, 3, 1)[i % 3]
    return str(total % 10)

def mdate(s, past):
    try:
        y, m, d = int(s[:2]), int(s[2:4]), int(s[4:6])
        y += 2000
        if past and y > dt.date.today().year: y -= 100
        return dt.date(y, m, d).isoformat()
    except ValueError:
        return None

def extract(img):
    big = img.convert("L").resize((1600, int(1600 * img.height / img.width)))
    text = pytesseract.image_to_string(big)
    lines = [l.replace(" ", "").upper() for l in text.splitlines()]
    lines = [l for l in lines if len(l) >= 30 and "<" in l]
    f, checks = {}, {}
    if len(lines) >= 2:  # passport (TD3) or visa (MRV) machine-readable zone
        a, b = lines[-2], lines[-1].ljust(44, "<")
        names = a[5:].split("<<")
        names[1:] = [re.sub(r"<[A-Z](<.*)?$", "", n) for n in names[1:2]]
        for i in (9, *range(13, 20), *range(21, 28)):  # digit-only positions: undo OCR letter mix-ups
            if i != 20: b = b[:i] + b[i].translate(str.maketrans("OQDILZSB", "00011258")) + b[i+1:]
        f = {"type": "Visa" if a[0] == "V" else "Passport",
             "name": " ".join(names[1:2] + names[:1]).replace("<", " ").strip(),
             "number": b[:9].strip("<"), "nationality": b[10:13],
             "dob": mdate(b[13:19], True), "gender": b[20],
             "expiry": mdate(b[21:27], False)}
        for k, s, e, c in (("number", 0, 9, 9), ("dob", 13, 19, 19), ("expiry", 21, 27, 27)):
            checks[k] = check(b[s:e]) == b[c]
    # visual-zone labels (visa extras, national ID, licence, permit)
    for key, pat in {"name": r"Name", "number": r"(?:Passport|Visa|ID|Licen[cs]e|Permit) (?:No|Number)",
                     "visa_type": r"Visa Type", "entries": r"Entries", "stay": r"(?:Stay )?Duration",
                     "dob": r"(?:DOB|Date of Birth)", "expiry": r"(?:Date of Expiry|Valid (?:Until|Till))"}.items():
        m = re.search(pat + r"\.?\s*[:\-]\s*(.+)", text, re.I)
        if m and not f.get(key):
            v = m.group(1).strip()
            d = re.match(r"(\d{2})[/\-.](\d{2})[/\-.](\d{4})", v)
            f[key] = f"{d[3]}-{d[2]}-{d[1]}" if d else v
    return f, checks

# ---------- Module 3: tampering ----------
def tampering(raw, img):
    issues = []
    meta = " ".join(str(v) for v in list(img.getexif().values()) + list(img.info.values()) if isinstance(v, str))
    for e in EDITORS:
        if e in meta.lower():
            issues.append((35, f"Image metadata names editing software: {e}"))
            break
    rgb = img.convert("RGB")
    buf = io.BytesIO(); rgb.save(buf, "JPEG", quality=90)
    diff = np.asarray(ImageChops.difference(rgb, Image.open(buf)), np.float32).max(axis=2)
    blocks = cv2.resize(diff, (max(1, rgb.width // 16), max(1, rgb.height // 16)), interpolation=cv2.INTER_AREA)
    mask = (blocks > max(8, blocks.mean() + 4 * blocks.std())).astype(np.uint8)
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    if any(s[4] >= 12 for s in stats[1:n]):
        issues.append((20, "Compression analysis (ELA) found an unusual region; inspect it"))
    heat = Image.fromarray(np.clip(diff * 15, 0, 255).astype(np.uint8))
    return issues, heat

# ---------- Module 4: face ----------
def embedding(img):
    if not (os.path.exists(DET) and os.path.exists(REC)): return None
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((800, 800))
    bgr = cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)
    det = cv2.FaceDetectorYN.create(DET, "", (bgr.shape[1], bgr.shape[0]))
    _, faces = det.detect(bgr)
    if faces is None: return None
    rec = cv2.FaceRecognizerSF.create(REC, "")
    v = rec.feature(rec.alignCrop(bgr, max(faces, key=lambda x: x[2] * x[3])))[0]
    return v / np.linalg.norm(v)

# ---------- Module 2 + risk score ----------
def screen(raw, live=None):
    img = Image.open(io.BytesIO(raw))
    f, checks = extract(img)
    issues, heat = tampering(raw, img)
    today = dt.date.today().isoformat()
    if not f.get("number"): issues.append((30, "Document number could not be read; check manually"))
    for k, ok in checks.items():
        if not ok: issues.append((30, f"MRZ check digit failed for {k}"))
    iso = lambda k: f.get(k) if re.fullmatch(r"\d{4}-\d\d-\d\d", str(f.get(k))) else None
    if iso("expiry") and iso("expiry") < today: issues.append((40, "Document has expired"))
    if not iso("expiry"): issues.append((10, "Expiry date not verified"))
    if not iso("dob"): issues.append((10, "Date of birth not verified"))
    if iso("dob") and iso("dob") > today: issues.append((40, "Date of birth is in the future"))
    c = db()
    hit = c.execute("select reason from watchlist where number=?", (f.get("number"),)).fetchone()
    if hit: issues.append((80, "Watchlist match: " + hit[0]))

    doc = embedding(img)
    face = "Not checked (add models and a live photo)"
    if doc is not None and live:
        p = embedding(Image.open(io.BytesIO(live)))
        if p is not None:
            sim = float(doc @ p)
            face = f"Similarity {sim:.2f}: " + ("match" if sim >= 0.363 else "no match")
            if sim < 0.363: issues.append((50, "Live face does not match document photo"))
    if doc is not None:
        for name, number, blob in c.execute("select name,number,face from log where face is not null"):
            if number != f.get("number") and name != f.get("name") and float(doc @ np.frombuffer(blob, np.float32)) >= 0.363:
                issues.append((60, f"Same face seen earlier as {name} ({number})"))
                break
    if live and face.startswith("Not checked"): issues.append((25, "Live photo could not be checked"))
    score = min(100, sum(p for p, _ in issues))
    level = "High" if score >= 60 else "Medium" if score >= 25 else "Low"
    r = {"fields": f, "score": score, "level": level, "face": face, "issues": [m for _, m in issues]}
    c.execute("insert into log values(?,?,?,?,?,?)", (dt.datetime.now().isoformat(timespec="seconds"),
              f.get("name"), f.get("number"), score, json.dumps(r), None if doc is None else doc.tobytes()))
    c.commit()
    return r, heat
