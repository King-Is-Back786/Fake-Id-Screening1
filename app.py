import io, base64
from flask import Flask, request, render_template_string
from engine import screen, db

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>Checkpoint screening</title><style>
body{font:16px/1.5 'Segoe UI',sans-serif;max-width:760px;margin:auto;padding:20px;background:#eef1f4;color:#17263a}
h1{border-bottom:4px double #17263a}label{display:block;margin:12px 0}
button{background:#17263a;color:#fff;border:0;padding:10px 20px}
.stamp{display:inline-block;border:5px double;padding:6px 18px;font-size:28px;font-weight:700;transform:rotate(-3deg)}
.Low{color:#13704a}.Medium{color:#9a6200}.High{color:#b3202a}
table{width:100%;border-collapse:collapse;background:#fff}td{border:1px solid #ccd3dc;padding:6px}img{max-width:100%}</style>
<h1>Checkpoint document screening</h1>
<form method=post enctype=multipart/form-data>
<label>Document image <input type=file name=doc accept=image/* required></label>
<label>Traveller's live photo (optional) <input type=file name=live accept=image/*></label>
<button>Screen document</button></form>
{% if error %}<p class=High>{{error}}</p>{% endif %}
{% if r %}<p class="stamp {{r.level}}">{{r.level}} risk, {{r.score}}/100</p>
<h2>Reasons</h2><ul>{% for i in r.issues %}<li>{{i}}{% else %}<li>No problems found by these checks{% endfor %}</ul>
<p>Face: {{r.face}}</p>
<h2>Extracted details</h2><table>{% for k,v in r.fields.items() %}<tr><td>{{k}}<td>{{v}}{% endfor %}</table>
<h2>Tampering heatmap</h2><img src="data:image/png;base64,{{heat}}">{% endif %}
<h2>Recent screenings</h2><table>{% for row in log %}<tr>{% for x in row %}<td>{{x}}{% endfor %}{% endfor %}</table>"""

@app.route("/", methods=["GET", "POST"])
def home():
    r = heat = error = None
    if request.method == "POST":
        try:
            live = request.files.get("live")
            r, h = screen(request.files["doc"].read(), live.read() if live and live.filename else None)
            b = io.BytesIO(); h.save(b, "PNG"); heat = base64.b64encode(b.getvalue()).decode()
        except OSError:
            error = "Could not process that file. Upload a JPG or PNG, and check Tesseract is installed."
    log = db().execute("select ts,name,number,score from log order by ts desc limit 10").fetchall()
    return render_template_string(PAGE, r=r, heat=heat, error=error, log=log)

if __name__ == "__main__":
    app.run()
