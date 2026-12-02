"""Merge everything into one page. usage: build_final.py RESULTS_FOLDER
Reads report_full/{report,regimes}.html, report_full/gaitshape and report/{events,gait,clips}.html; writes
RESULTS_FOLDER/PR<n>_FINAL_REPORT.html. RESULTS_FOLDER needs policy.json; notes.html (reviewed findings) is optional."""
import html
import json
import re
import struct
import sys
from pathlib import Path
from urllib.parse import unquote

R = Path(sys.argv[1]).resolve()
CFG = json.loads((R / "policy.json").read_text())
OUT = R / f"PR{CFG['pr']}_FINAL_REPORT.html"
LABEL = CFG.get("label") or f"PR #{CFG['pr']}"
TITLE = f"{LABEL} ({CFG['commit']}): final test report"
full = (R / "report_full/report.html").read_text()
regimes = (R / "report_full/regimes.html").read_text()
first = {n: (R / f"report/{n}.html").read_text() for n in ("events", "gait", "clips")}


def esc_(x):
    return html.escape(str(x))


def once(s, old, new):
    assert s.count(old) == 1, (old[:70], s.count(old))
    return s.replace(old, new)


def paths(s, mapping):
    for old, new in mapping:
        s = re.sub(r"""((?:src|href|poster)=(["']))""" + re.escape(old), lambda m: m.group(1) + new, s)
    return s


def main_of(s):
    s = s[s.index("<main>") + 6:s.rindex("</main>")]
    return re.sub(r"^<h1>.*?</h1>", "", s, count=1, flags=re.S)


head = full[:full.index("<nav>")]
head = once(head, f"<title>{LABEL} full test report</title>", f"<title>{TITLE}</title>")
nav = full[full.index("<nav>") + 5:full.index("</nav>")]
body = full[full.index("<main>") + 6:full.rindex("</main>")]
body = paths(body, [("../report/", "report/"), ("../clips/", "clips/"), ("fig/", "report_full/fig/"),
                    ("reg/", "report_full/reg/"), ("gaitshape/", "report_full/gaitshape/")])

# ---- chapter 0: findings written after review, if any (RESULTS_FOLDER/notes.html)
notes = R / "notes.html"
if notes.exists():
    a = "<h2 id='score'>"
    body = once(body, a, "<h2 id='standout'>0.0 What stands out</h2><div class='found'>" + notes.read_text() + "</div>" + a)
    nav = once(nav, "<a class='l2' href='#score'>", "<a class='l2' href='#standout'>0.0 What stands out</a><a class='l2' href='#score'>")

# ---- chapter 6: every gait shape picture, then the regime browser
start = body.index("<h1 id='gait'>")
cut = body.index("</h1>", start) + 5
old_end = body.index("<p class='what'>", cut)               # drops the earlier link box and four pictures
shapes = [("flat_overlay", "How the wheel loop changes shape with speed (flat)"), ("flat_low", "Flat, low speeds, leg by leg"),
          ("flat_high", "Flat, 4 m/s and above, leg by leg (6 to 8.5 from the 14 s runs)"), ("dash_bands", "By actual speed during the 100 m dashes"),
          ("terrain_level", "Flat, grass and gravel by commanded speed"), ("terrain_ramp15", "15° ramp: heading × commanded speed"),
          ("terrain_ramp25", "25° ramp: heading × commanded speed"), ("flat_turn", "Flat: turning and sideways")]
def shape_pics(f, t):
    if not (R / f"report_full/gaitshape/{f}.png").exists():
        return ""
    out = f"<h3 id='gs-{f}'>{t}</h3><p class='what'><b>Body frame, hip as origin.</b> x forward and z up along the trunk, cm; body pitch and bounce are removed.</p>" \
          f"<p><a href='report_full/gaitshape/{f}.png'><img loading='lazy' src='report_full/gaitshape/{f}.png' alt='{t}, body frame'></a></p>"
    if (R / f"report_full/gaitshape/{f}_ground.png").exists():
        out += (f"<p class='what'><b>Ground frame, hip held only in x.</b> x = distance from the hip along the heading in the ground plane, cm; "
                f"height = above the ground plane (0, brown), cm; dashed line 8.6 cm = wheel centre when the wheel touches; hip height drawn at x = 0.</p>"
                f"<p><a href='report_full/gaitshape/{f}_ground.png'><img loading='lazy' src='report_full/gaitshape/{f}_ground.png' alt='{t}, ground frame'></a></p>")
    return out


block = ("<h2 id='g-shapes'>6.0 Gait shape in the speed regimes</h2><p>Wheel and knee paths seen from the side, each in two frames: the robot's own frame with the hip as the "
         "origin, and the ground frame where the hip is held still only in the forward direction and the ground is height 0. Click a picture for full size.</p>"
         + "".join(shape_pics(f, t) for f, t in shapes))
body = body[:cut] + block + body[old_end:]

script = regimes[regimes.index("<script>") + 8:regimes.rindex("</script>")]
assert script.count("src='../${c}'") == 1
script = script.replace("src='../${c}'", "src='${c}'").replace('"reg/', '"report_full/reg/')
browser = ("<h2 id='g-browser'>6.6 Regime browser: every command regime</h2><p>Pick terrain, forward, sideways and turn command, or step with the arrows.</p>"
           "<div id='regbox'><p><span id='sel'></span> <button id='prev'>◀</button> <button id='next'>▶</button></p><div id='out'></div></div>"
           f"<script>(()=>{{{script}}})()</script>")
body = once(body, "<h1 id='path'>", browser + "<h1 id='path'>")
body = body.replace("<a href='regimes.html'><b>Open the regime browser</b></a>", "<a href='#g-browser'><b>Go to the regime browser</b></a>")
nav = once(nav, "<a class='l2' href='#g-names'>", "<a class='l2' href='#g-shapes'>6.0 Gait shape by speed</a><a class='l2' href='#g-names'>")
nav = once(nav, "<a class='l1' href='#path'>", "<a class='l2' href='#g-browser'>6.6 Regime browser</a><a class='l1' href='#path'>")
nav = re.sub(r"<a class='l1' href='(?:gait_shapes|regimes)\.html'>.*?</a>", "", nav)
nav = "<a class='l1' href='#g-shapes'>▶ Gait shapes by speed</a><a class='l1' href='#g-browser'>▶ Regime browser</a>" + nav

# ---- 0.3 how to read the graphs, and the axis check of every figure
audit = R / "axes_audit.txt"
problems = sorted(set(audit.read_text().split("\n")) - {""}) if audit.exists() else []
GUIDE = [
    ("Scales", "Every axis is linear unless its label ends in [log scale]. Heat maps: the number in each cell is the value; the colour scale is linear and its range is "
               "written on the colour bar; an empty cell means no runs. Two-dimensional histograms and hexagon plots count 50 Hz samples on a log colour scale."),
    ("Units", "Speed m/s; turn rate rad/s; joint speed rad/s; angles in degrees (°) unless marked rad; torque N·m; paths and distances m; body geometry, "
              "clearance and gait shapes cm; time s; frequency Hz; spectral energy density (signal unit)²/Hz; jerk (signal unit/s²)² shown as log10; "
              "cost of transport dimensionless; percentages are % of runs unless the label says otherwise."),
    ("Commands", "vx forward (positive) or reverse, vy sideways (left positive), wz turn rate (anticlockwise seen from above positive). Most graphs use the commanded "
                 "vx on the x axis. Each command is held 6 s from standstill, which is too short to reach the top commands: section 2.1 and the dashes give the speed actually reached."),
    ("Terrain names", "flat, grass, gravel; rSS_hHHH = SS° ramp with the robot heading HHH° from straight uphill (h000 uphill, h090 across the slope, h180 downhill)."),
    ("Frames", "Body frame: x forward, y left, z up along the trunk; origin at the hip (gait shapes, side views) or the body centre (views from above). "
               "Ground frame: in the ground plane (the ramp surface on ramps), x along the robot's heading, height along the ground's normal. "
               "Roll and pitch are relative to the ground surface; the 70° tip-over is relative to gravity. Paths seen from above draw the sideways axis reversed so that left is on the left when facing forward."),
    ("Legs and joints", "FL front left, FR front right, RL rear left, RR rear right; each leg has hip, thigh, calf (knee) and wheel joints."),
    ("Sampling", "Recorded data 50 Hz; events and jerk from the 2000 Hz physics; erraticness spectra from the 50 Hz policy outputs and feedback."),
]
guide = ("<h2 id='reading'>0.3 Reading the graphs: axes, units and frames</h2>" + "<table>" + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in GUIDE) + "</table>"
         + f"<p class='what'><b>Axis check.</b> Every saved figure was checked for named axes (both axes of every panel with data, every colour bar): "
         + (f"<b>{len(problems)} problem(s)</b>:</p><ul>" + "".join(f"<li>{esc_(x)}</li>" for x in problems[:60]) + "</ul>" if problems else "no problems found.</p>"))
body = once(body, "<h1 id='events'>", guide + "<h1 id='events'>")
nav = once(nav, "<a class='l1' href='#events'>", "<a class='l2' href='#reading'>0.3 Reading the graphs</a><a class='l1' href='#events'>")

# ---- chapter 13: the clip gallery inside the page
clips = paths(main_of(first["clips"]), [("../clips/", "clips/")])
clips = clips[:clips.index("<hr>")]
cscript = clips[clips.index("<script>"):]
clips = clips[:clips.index("<script>")]
cscript = cscript.replace("querySelectorAll('select')", "querySelectorAll('#clipbox select')").replace("querySelectorAll('.card')", "querySelectorAll('#clipbox .card')")
cscript = cscript.replace("getElementById('n')", "getElementById('clipn')").replace("<script>", "<script>(()=>{").replace("</script>", "})()</script>")
clips = once(clips, "<span id='n'></span>", "<span id='clipn'></span>")
body, k = re.subn(r"(<h1 id='clips'>13\. All video clips</h1>)<p>.*?</p>", lambda m: m.group(1) + f"<div id='clipbox'>{clips}</div>{cscript}", body, count=1, flags=re.S)
assert k == 1

# ---- appendices from the first report
ev = paths(main_of(first["events"]), [("../clips/", "clips/"), ("fig/", "report/fig/")])
tipped = ev[ev.index("<h2>Every run that tipped over"):ev.index("<hr>")].replace("<h2>", "<h2 id='app-tipped'>A. ", 1)
cmdt = ""
for title in ("By commanded forward speed", "By commanded yaw rate", "By commanded sideways speed", "Braking after a 14 s run-up, by command"):
    i = ev.find(f"<h2>{title}</h2>")
    if i >= 0:
        cmdt += ev[i:ev.index("</table>", i) + 8].replace("<h2>", "<h3>").replace("</h2>", "</h3>")
gp = paths(main_of(first["gait"]), [("../clips/", "clips/"), ("fig/", "report/fig/")])
gp = gp[:gp.index("<hr>")].replace("<h2>", "<h3>").replace("</h2>", "</h3>")
contact = sorted(p.name for p in (R / "report/fig").glob("contact_*.png"))
cmaps = "".join(f"<figure style='margin:0'><a href='report/fig/{n}'><img class='thumb' loading='lazy' src='report/fig/{n}'></a><figcaption>{n[8:-4]}</figcaption></figure>" for n in contact)
app = ("<h1 id='appendix'>15. Appendices</h1>" + tipped + "<h2 id='app-cmd'>B. Events by command</h2>" + cmdt
       + "<h2 id='app-gait'>C. DriveLab gait pictures and gait numbers by terrain and speed</h2>" + gp
       + f"<h2 id='app-contact'>D. DriveLab contact maps ({len(contact)})</h2><div class='grid'>{cmaps}</div>")
body = once(body, "<h1 id='method'>", "<h1 id='method'>") + app
nav += ("<a class='l1' href='#appendix'>15. Appendices</a><a class='l2' href='#app-tipped'>A. Every run that tipped</a><a class='l2' href='#app-cmd'>B. Events by command</a>"
        "<a class='l2' href='#app-gait'>C. Gait pictures and numbers</a><a class='l2' href='#app-contact'>D. Contact maps</a>")

body, k = re.subn(r"<p>Every event of every run, with.*?</p>", "<p>Every run that tipped is listed in <a href='#app-tipped'>appendix A</a>; every event of every run is in metrics_all.json.</p>", body, count=1, flags=re.S)
assert k <= 1

# ---- nothing hidden; videos load only when pressed; stable layout
body = body.replace("<details>", "<details open>")


def placeholder(m):
    attrs = m.group(1)
    src = re.search(r"""src=(["'])(.*?)\1""", attrs).group(2)
    poster = re.search(r"""poster=(["'])(.*?)\1""", attrs)
    style = f"background-image:url({poster.group(2)})" if poster else ""
    return f"<div class='ph' data-v='{src}' style='{style}'><span>▶ play</span></div>"


parts = re.split(r"(<script>.*?</script>)", body, flags=re.S)
body = "".join(p if p.startswith("<script>") else re.sub(r"<video\b([^>]*)></video>", placeholder, p) for p in parts)


def size(p):
    b = p.read_bytes()[:200000]
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    i = 2
    while b[:2] == b"\xff\xd8" and i + 9 < len(b):
        marker, length = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + length
    return None


def sized(m):
    tag = m.group(0)
    src = re.search(r"""src=(["'])(.*?)\1""", tag)
    if "${" in tag or not src:
        return tag
    if "loading=" not in tag:
        tag = tag.replace("<img", "<img loading='lazy'", 1)
    f = R / unquote(src.group(2))
    if f.exists() and " width=" not in tag and "width:" not in tag and "class=\"thumb\"" not in tag and "class='thumb'" not in tag:
        wh = size(f)
        if wh:
            tag = tag.replace("<img", f"<img width='{wh[0]}' height='{wh[1]}'", 1)
    return tag


parts = re.split(r"(<script>.*?</script>)", body, flags=re.S)
body = "".join(p if p.startswith("<script>") else re.sub(r"<img\b[^>]*>", sized, p) for p in parts)
extra = ("<style>.ph{position:relative;width:100%;min-width:300px;aspect-ratio:1040/480;background:#1b1d21 center/cover no-repeat;border-radius:4px;cursor:pointer;display:flex;align-items:center;justify-content:center}"
         ".ph span{background:rgba(0,0,0,.65);color:#fff;padding:8px 16px;border-radius:20px}.ph video{position:absolute;inset:0;width:100%;height:100%}"
         "#regbox img{max-width:100%}#fold{display:block;margin:6px;padding:4px 8px}</style>")
js = ("<script>document.addEventListener('click',e=>{const p=e.target.closest('.ph');if(!p||p.querySelector('video'))return;const v=document.createElement('video');"
      "v.src=p.dataset.v;v.controls=true;v.autoplay=true;p.innerHTML='';p.appendChild(v)});"
      "let open=true;document.getElementById('fold').onclick=()=>{open=!open;document.querySelectorAll('details').forEach(d=>d.open=open)};</script>")
foot_start = body.rfind("<hr>")
OUT.write_text(head + extra + "<nav><button id='fold'>Fold / unfold extra sections</button>" + nav + "</nav><main><h1 style='margin-top:0'>" + TITLE + "</h1>"
               + body + "</main>" + js)

# ---- checks
s = OUT.read_text()
static = re.sub(r"<script>.*?</script>", "", s, flags=re.S)
refs = {unquote(m[1]) for m in re.findall(r"""(?:src|href|poster|data-v)=(["'])(.*?)\1""", static) if not m[1].startswith("#")}
refs |= set(re.findall(r"background-image:url\(([^)]+)\)", static))
refs |= set(re.findall(r'"((?:report_full/reg|clips)/[^"]+\.(?:png|mp4))"', s))
missing = sorted(r for r in refs if not (R / r.split("#")[0]).exists())
ids = re.findall(r"""id=["']([^"'$]+)["']""", static)
anchors = set(re.findall(r"""href=["']#([^"']+)["']""", s))
print(f"{OUT.name}: {len(s) / 1e6:.2f} MB, {len(refs)} files referenced, {len(missing)} missing {missing[:8]}")
print("duplicate ids:", sorted({i for i in ids if ids.count(i) > 1})[:8], "| broken anchors:", sorted(anchors - set(ids)))
print("axis check:", len(problems), "problem(s)", problems[:5])
print("pictures:", static.count("<img"), "| clips:", len({r for r in refs if r.endswith(".mp4")}), "| links to other pages:", sorted({r for r in refs if r.endswith(".html")}))
