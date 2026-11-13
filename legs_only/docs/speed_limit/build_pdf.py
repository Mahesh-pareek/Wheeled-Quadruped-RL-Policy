import json
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
                                KeepTogether, PageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

import os
OUT = os.environ.get("SPEEDLIMIT_OUT", ".")
# Times New Roman is not installed on this machine; Liberation Serif is its metric-compatible
# stand-in (same glyph widths, so line breaks match).  If you have the real TTFs, set TNR_DIR.
FD = os.environ.get("TNR_DIR", "/usr/share/fonts/truetype/liberation2")
_f = ("LiberationSerif-%s.ttf" if not os.environ.get("TNR_DIR") else "times%s.ttf")
_names = ({"R": "Regular", "B": "Bold", "I": "Italic", "BI": "BoldItalic"} if not os.environ.get("TNR_DIR")
          else {"R": "", "B": "bd", "I": "i", "BI": "bi"})
pdfmetrics.registerFont(TTFont("DV", f"{FD}/{_f % _names['R']}"))
pdfmetrics.registerFont(TTFont("DV-B", f"{FD}/{_f % _names['B']}"))
pdfmetrics.registerFont(TTFont("DV-I", f"{FD}/{_f % _names['I']}"))
pdfmetrics.registerFont(TTFont("DV-BI", f"{FD}/{_f % _names['BI']}"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

res = json.load(open(f"{OUT}/sim.json"))
tip = json.load(open(f"{OUT}/tip.json")); B, Y, MU = tip["base"], tip["pay"], tip["mu"]
INK, BLUE, ORANGE, RED, PALE = colors.HexColor("#1d2733"), colors.HexColor("#2f6fb3"), colors.HexColor("#e08a1e"), colors.HexColor("#c0392b"), colors.HexColor("#eef3f9")

body = ParagraphStyle("body", fontName="DV", fontSize=12, leading=16.5, textColor=INK, spaceAfter=7)
small = ParagraphStyle("small", parent=body, fontSize=12, leading=16, textColor=colors.HexColor("#4b5661"))
h1 = ParagraphStyle("h1", fontName="DV-B", fontSize=16, leading=20, textColor=BLUE, spaceBefore=12, spaceAfter=6, keepWithNext=1)
title = ParagraphStyle("title", fontName="DV-B", fontSize=22, leading=27, textColor=INK, spaceAfter=4)
sub = ParagraphStyle("sub", fontName="DV", fontSize=12, leading=16, textColor=colors.HexColor("#4b5661"), spaceAfter=10)
eq = ParagraphStyle("eq", fontName="DV-B", fontSize=14, leading=20, alignment=TA_CENTER, textColor=INK, spaceBefore=3, spaceAfter=3)
eq2 = ParagraphStyle("eq2", parent=eq, fontSize=12, leading=17)
cap = ParagraphStyle("cap", parent=small, alignment=TA_CENTER, spaceAfter=10)
cell = ParagraphStyle("cell", parent=body, fontSize=12, leading=15, spaceAfter=0)
cellb = ParagraphStyle("cellb", parent=cell, fontName="DV-B")

def P(t, s=body): return Paragraph(t, s)
def box(flow, bg=PALE, line=BLUE):
    t = Table([[flow]], colWidths=[170 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("BOX", (0, 0), (-1, -1), 1.1, line),
                           ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return t
def img(name, w=165):
    from PIL import Image as PI
    iw, ih = PI.open(f"{OUT}/{name}").size
    return Image(f"{OUT}/{name}", width=w * mm, height=w * mm * ih / iw)

S = []
S += [P("The Speed Limit of a Robot<br/>with Wheels on Its Legs", title),
      P("A step-by-step proof, written so that anyone can follow it", sub)]

# ------------------------------------------------------------------ 1
S += [P("1. The question", h1),
      P("Our robot, DHAV-Hy, has four legs, and each leg ends in a wheel. Using the wheels alone, it can roll at "
        "about <b>3.44 m/s</b>. Using its legs alone with the wheels locked, the best policy we trained reached "
        "about <b>5.85 m/s</b>. So what happens if the robot uses <i>both at once</i>? "
        "Is there a speed it can never beat, however clever its controller? "
        "This note proves that such a limit exists, works out what it is, and says honestly what the proof does not cover.")]

# ------------------------------------------------------------------ 2
S += [P("2. The big idea: speeds add", h1),
      P("Picture walking along a moving walkway at an airport. Your speed over the floor is the walkway's speed "
        "<i>plus</i> your own walking speed. The robot works the same way. "
        "As the wheel rolls, its bottom touches the ground and stays still, so the wheel carries the axle forward "
        "at the wheel's rim speed. On top of that, the leg swings the body forward relative to the axle. "
        "The two speeds simply add up."),
      img("fig1.png", 150),
      P("<b>Figure 1.</b> The example from the hypothesis: the wheel contributes 3.44 m/s and the leg contributes "
        "another 3.44 m/s, so the body moves at twice the wheel's top speed.", cap)]

# ------------------------------------------------------------------ 3
syms = [[P("Symbol", cellb), P("What it means", cellb)],
        [P("<b>V</b>", cell), P("How fast the robot's body moves forward over the ground (m/s).", cell)],
        [P("<b>R</b>", cell), P("How fast the rim of the wheel moves past the axle (m/s). This is the wheel's spin speed times its radius.", cell)],
        [P("<b>s</b>", cell), P("How fast the leg swings the axle <i>backward</i> relative to the body (m/s). A leg that sweeps backward has a positive s.", cell)],
        [P("<b>c</b>", cell), P("How fast the bottom of the wheel slides <i>forward</i> over the ground (m/s). If c = 0, the wheel is not sliding at all.", cell)],
        [P("<b>v</b>", cell), P("The wheel's top rim speed: 40 rad/s × 0.086 m = <b>3.44 m/s</b>.", cell)],
        [P("<b>s<sub>max</sub></b>", cell), P("The fastest the leg can possibly swing backward.", cell)],
        [P("<b>V*</b>", cell), P("The speed limit we are looking for.", cell)]]
t = Table(syms, colWidths=[22 * mm, 148 * mm], repeatRows=1)
t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), PALE), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c5cfd9")),
                       ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
S += [P("3. Words and symbols", h1), t, Spacer(1, 6)]

# ------------------------------------------------------------------ 4-6
S += [P("4. Step 1: how the speeds fit together", h1),
      P("The body moves at V. The leg sweeps the axle backward relative to the body at s, so the axle itself moves "
        "over the ground at <b>V − s</b>. The rim of the wheel moves backward past the axle at R, so the bottom of "
        "the wheel moves over the ground at:"),
      P("c = (V − s) − R", eq),
      P("When the wheel rolls without sliding, c = 0, and therefore:"),
      box(P("V = R + s", eq)),
      Spacer(1, 4),
      P("With R = 3.44 and s = 3.44, this gives V = 6.88 m/s, which is Figure 1."),

      P("5. Step 2: the ground can push you forward in only one situation", h1),
      P("Friction always <i>resists sliding</i>. That gives three cases for the bottom of the wheel:"),
      P("• If it slides <b>forward</b> over the ground (c &gt; 0), friction pushes the robot <b>backward</b>.<br/>"
        "• If it slides <b>backward</b> (c &lt; 0), friction pushes the robot <b>forward</b>.<br/>"
        "• If it does not slide (c = 0), the wheel grips, and it can push or pull.", body),
      P("So the ground can push the robot forward only when c ≤ 0. Writing c out from Step 1:"),
      box(P("c ≤ 0 &nbsp;&nbsp;means&nbsp;&nbsp; V ≤ R + s", eq)),
      Spacer(1, 4),
      P("In words: <b>the ground can only speed you up while you are going slower than the wheel and the leg together "
        "can \"deliver\"</b>. Once you are faster than R + s, the ground can only slow you down."),

      P("6. Step 3: each part has a top speed", h1),
      P("The wheel's rim cannot move faster than its motor allows, so R ≤ v. The leg cannot swing faster than its "
        "joints allow, so s ≤ s<sub>max</sub>. Putting these into Step 2: whenever the ground is able to push the "
        "robot forward, V ≤ v + s<sub>max</sub>.")]

# ------------------------------------------------------------------ 7
thm = [P("<b>Theorem.</b> On flat ground, starting from rest, and under the assumptions listed in Section 12, the robot's "
         "forward speed can never exceed", body),
       P("V* = v + s<sub>max</sub>", eq),
       P("<b>Proof.</b><br/>"
         "1. Only the ground can speed the robot up forward. Gravity pulls straight down, and air only slows it.<br/>"
         "2. The ground can push forward only if V ≤ R + s (Step 2).<br/>"
         "3. Since R ≤ v and s ≤ s<sub>max</sub>, that requires V ≤ v + s<sub>max</sub> = V* (Step 3).<br/>"
         "4. So once the speed reaches V*, the ground can no longer push forward. The speed can reach V* at most, and "
         "can never pass it. &nbsp;■", body),
       P("The proof uses only friction and the two top speeds. It makes no assumption about <i>how</i> the robot is controlled, "
         "so no controller, however clever, can get around it.", small)]
S += [KeepTogether([P("7. The theorem", h1), box(thm, bg=colors.HexColor("#fff7ea"), line=ORANGE)])]

# ------------------------------------------------------------------ 8
S += [P("8. Putting numbers on it", h1),
      P("<b>The wheel's top speed.</b> v = 40 rad/s × 0.086 m = <b>3.44 m/s</b>."),
      P("<b>The leg's top sweep speed.</b> A stick of length L that spins at w rad/s has a tip that moves at no more than "
        "L × w. Each leg is two sticks: a thigh of 0.25 m and a lower leg of 0.221 m, measured from the knee to the axle. "
        "The hip swings the whole leg (reach at most 0.25 + 0.221 = 0.471 m) at up to 19.03 rad/s. "
        "The knee swings the lower leg (0.221 m) at up to 9.52 rad/s. Neither can add more than its stick times its spin, so:"),
      P("s<sub>max</sub> ≤ 0.471 × 19.03 + 0.221 × 9.52 = 8.96 + 2.10 = 11.06 m/s", eq2),
      P("(The third joint, the sideways hip, swings the leg to the side, so it adds nothing to forward speed.)"),
      P("<b>The ceiling.</b> V* = 3.44 + 11.06 = <b>14.5 m/s</b>."),
      box(P("<b>This ceiling is very high on purpose.</b> It lets every joint run at its top speed at the same time. A motor "
              "at its top speed makes no force at all, so it could not hold the robot up. Treat 14.5 m/s as a roof that "
              "nothing can touch, not as a prediction. The next section gives a more realistic picture.", body))]

# ------------------------------------------------------------------ 9
S += [P("9. Where the \"2v\" idea fits", h1),
      P("The hypothesis was: if the legs can sweep at the wheel's top speed (s = v), the body reaches <b>2v = 6.88 m/s</b>. "
        "That is correct, and Section 4 shows why. But 2v is not the limit. The limit is <b>v + s<sub>max</sub></b>, "
        "and 2v is what you get only when s<sub>max</sub> happens to equal v."),
      P("Our legs can sweep faster than v. With the wheels locked, a planted foot moves backward relative to the body "
        "exactly as fast as the body moves forward. So the best legs-only policy (5.85 m/s) tells us the legs can "
        "sweep at about 5.85 m/s. Adding the wheel gives a rough, <i>untested</i> estimate of 3.44 + 5.85 ≈ <b>9.3 m/s</b>."),
      img("fig2.png", 158),
      P("<b>Figure 2.</b> The speed ladder. Solid bars are calculated or measured. The hatched bar is an estimate that "
        "nobody has tested. The dashed bar is the ceiling proven here.", cap)]


# ------------------------------------------------------------------ 10 toppling
def f2(x): return f"{x:.2f}"
yaw_rows = [[P("Forward speed", cellb), P("Empty robot", cellb), P("With 10 kg payload", cellb)]]
for V in ("2.0", "3.44", "5.0", "6.88"):
    yaw_rows.append([P(f"{float(V):.2f} m/s", cell), P(f"{B['yaw'][V]:.2f} rad/s &nbsp;({B['yaw'][V]*57.3:.0f}°/s)", cell), P(f"{Y['yaw'][V]:.2f} rad/s &nbsp;({Y['yaw'][V]*57.3:.0f}°/s)", cell)])
ty = Table(yaw_rows, colWidths=[40 * mm, 65 * mm, 65 * mm])
ty.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), PALE), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c5cfd9")),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
S += [PageBreak() if False else Spacer(1, 2),
      P("10. Can it tip over first? Toppling checks", h1),
      P("The speed ceiling says how fast the robot <i>could</i> go. A fast robot also has to stay upright while it speeds up, "
        "brakes and turns. A tall, narrow robot tips over easily, like a bus braking hard. This section checks that, using the real "
        "dimensions of DHAV-Hy taken from its model in its default standing pose."),
      P("<b>The robot's size.</b> Total mass m = %.1f kg. The centre of mass is h = <b>%.3f m</b> above the ground. The wheels form a "
        "rectangle: %.3f m from front to back and t = <b>%.3f m</b> from left to right. The centre of mass sits %.3f m behind the front "
        "wheels (d<sub>front</sub>) and %.3f m in front of the rear wheels (d<sub>rear</sub>)." % (B["mass"], B["h"], B["d_front"] + B["d_rear"], 2 * B["half"], B["d_front"], B["d_rear"]), body),
      P("Check 1: braking or speeding up", ParagraphStyle("h2", parent=body, fontName="DV-B", fontSize=12, textColor=BLUE, spaceBefore=6, spaceAfter=3, keepWithNext=1)),
      P("When the robot brakes, the ground pushes it backward at wheel level while gravity acts at the height of the centre of mass. "
        "These two forces twist the robot forward over its front wheels. Gravity resists the twist with a strength of m·g·d. "
        "The robot tips when the twist wins:"),
      box(P("it tips when &nbsp; a &gt; g × d ÷ h", eq)),
      Spacer(1, 4),
      P("Here a is how hard it brakes (or speeds up, using the rear distance), g = 9.81 m/s², d is the distance from the centre of mass "
        "to the wheels it would tip over, and h is the height of the centre of mass."),
      P("Check 2: which happens first, tipping or sliding?", ParagraphStyle("h2b", parent=body, fontName="DV-B", fontSize=12, textColor=BLUE, spaceBefore=6, spaceAfter=3, keepWithNext=1)),
      P("The wheels can only push with a force of friction × weight, so the hardest the robot can brake or speed up is a = μ·g, "
        "where μ is the friction coefficient (0.6 in our simulator). The robot slides before it tips whenever μ·g is smaller "
        "than g·d/h. In other words:"),
      box(P("slides first if &nbsp; d ÷ h &gt; μ &nbsp;&nbsp;&nbsp; and tips first if &nbsp; d ÷ h &lt; μ", eq)),
      Spacer(1, 4),
      img("fig4.png", 158),
      P("<b>Figure 4.</b> Tip or slide? Bars to the right of the dashed line mean the robot slides first, which is the safe outcome. "
        "Bars to the left mean it tips first.", cap),
      P(f"<b>Braking and speeding up are safe on this friction.</b> d/h is {B['r_brake']:.2f} for braking and {B['r_accel']:.2f} for speeding up, "
        f"both above μ = {MU}. So the wheels slip before the robot pitches over. The tipping accelerations are {B['a_brake']:.1f} m/s² and "
        f"{B['a_accel']:.1f} m/s², against a friction limit of {MU*9.81:.1f} m/s². <b>But the margin is thin with a payload:</b> with 10 kg on top, "
        f"braking falls to {Y['r_brake']:.2f}, which is almost exactly the friction coefficient. On a grippier surface (μ above {Y['r_brake']:.2f}) "
        f"a hard stop, or a wheel that locks as it lands, could flip the robot forward. The task statement warns that surface friction cannot be assumed."),
      P("Check 3: turning at speed", ParagraphStyle("h2c", parent=body, fontName="DV-B", fontSize=12, textColor=BLUE, spaceBefore=6, spaceAfter=3, keepWithNext=1)),
      P("When the robot turns at forward speed V with a yaw rate ω, it must accelerate sideways at a<sub>side</sub> = V × ω. "
        "Now the tipping line is the row of outer wheels, a distance t/2 from the centre of mass, and the same argument gives:"),
      box(P("it rolls over when &nbsp; V × ω &gt; g × (t ÷ 2) ÷ h", eq)),
      Spacer(1, 4),
      P(f"<b>This is the check that fails first.</b> For the empty robot, t/(2h) = {B['r_roll']:.2f}, which is <i>below</i> μ = {MU}. "
        f"So on this friction the robot rolls over <i>before</i> its wheels slide sideways, at a lateral acceleration of {B['a_roll']:.1f} m/s² "
        f"(with payload {Y['a_roll']:.1f} m/s²)."),
      KeepTogether([P("That sets a maximum turn rate for each forward speed:"), ty]), Spacer(1, 4),
      P(f"The task asks for comfortable yaw at high forward speed. Our policies were trained with yaw commands up to ±1 rad/s. "
        f"At 5 m/s that is {1.0 * 5.0:.1f} m/s² of sideways acceleration, which is already {100 * 5.0 / B['a_roll']:.0f}% of the tipping limit for the empty robot "
        f"and <b>{100 * 5.0 / Y['a_roll']:.0f}% with the payload</b>. The sideways acceleration from a full yaw command at speed gets close to rolling the robot, or past it."),
      P("Check 4: the 250 N sideways shove", ParagraphStyle("h2d", parent=body, fontName="DV-B", fontSize=12, textColor=BLUE, spaceBefore=6, spaceAfter=3, keepWithNext=1)),
      P(f"A steady sideways push at the height of the centre of mass tips the robot only above m·g·(t/2)/h = <b>{B['static_push']:.0f} N</b> "
        f"({Y['static_push']:.0f} N with payload). The shove is 250 N, which is more than that, but it lasts only 0.1 s, "
        f"so we have to ask whether it adds enough energy. The shove gives the robot a sideways kick of 250 × 0.1 = 25 N·s. "
        f"To tip, the robot must rotate far enough to lift its centre of mass over the outer wheels, a rise of "
        f"{B['rise'] * 100:.1f} cm, which takes {B['Etip']:.1f} J. The most rotational energy the kick can deliver at the height of the centre "
        f"of mass is (25 × h)² ÷ (2 m r²) = <b>{B['Emax']:.1f} J</b> (r is the distance from the centre of mass to the outer wheels, "
        f"{B['r']:.3f} m, and this uses the smallest possible rotational inertia, so the real value is lower)."),
      box(P(f"<b>Result.</b> {B['Emax']:.1f} J is less than {B['Etip']:.1f} J, so a robot holding one fixed pose does not tip, but only with about 10% to spare. "
            f"A shove applied higher than about <b>{B['hp']:.2f} m</b> could tip it. With the 10 kg payload the energy is {Y['Emax']:.1f} J against "
            f"{Y['Etip']:.1f} J needed, a much larger margin. In simulation our policy took this shove at 3 m/s and leaned to about 13° without falling.", body)),
      Spacer(1, 4),
      P("<b>What these checks assume.</b> The robot is frozen in its default pose, and the wheel contact points are directly under the axles. "
        "A real robot moves its legs to catch itself, so these are conservative stability checks and not a promise that it will fall. "
        "Friction is 0.6 as in our simulator, but real friction is unknown. The payload is placed 0.10 m above the base, directly over the base origin.", small)]

# ------------------------------------------------------------------ 10
S += [P("11. A numerical check of the logic", h1),
      P(f"To catch mistakes in the argument, we simulated a simple model with exactly the assumptions of the proof: "
        f"one lump of mass, flat ground, a wheel with sliding friction, and a controller that may set the wheel speed R and the "
        f"leg sweep s to <i>anything</i> within their limits and switch them or lift the wheel at any moment. We ran "
        f"{res['random_n'] + res['extreme_n'] + 1:,} different controllers, including one that pushes as hard as possible all the time. "
        f"The fastest speed any of them reached was <b>{max(res['random_max'], res['extreme_max'], res['adversary_max']):.2f} m/s</b>. "
        f"The ceiling is {res['Vstar']:.2f} m/s. The count of times it was exceeded: <b>{res['violations']}</b>. "
        f"The all-out controller climbed to exactly the ceiling and stayed there."),
      img("fig3.png", 150),
      P("<b>Figure 3.</b> Body speed over time for several controllers. None passes the dashed ceiling.", cap),
      P("This only checks that the argument is internally consistent. It is not new evidence about the real robot.", small)]

# ------------------------------------------------------------------ 11
S += [P("12. What the proof leaves out", h1),
      P("<b>Assumptions.</b> Flat ground, straight-line motion, the wheel gripping or sliding with ordinary friction, "
        "and the wheel rim never moving faster than its motor's top speed relative to the axle.", body),
      P("<b>What it does not cover:</b>"),
      P("• <b>Heavy legs.</b> About 65% of DHAV-Hy's 22.9 kg is in its limbs (14.8 kg), not in the body. The proof treats the robot "
        "as one lump. With heavy legs, swinging them can trade speed between the body and the legs, so the exact ceiling can shift.<br/>"
        "• <b>Real motors.</b> A motor's force drops as it speeds up. At the wheel's top speed it pushes with only about 18 N per wheel. "
        "That limits how hard the robot can <i>accelerate</i> at high speed. It does not change the ceiling.<br/>"
        "• <b>Hills and bumps.</b> Tipping on flat ground is checked in Section 10, but only for a robot that holds one fixed pose.<br/>"
        "• <b>The real robot.</b> The 9.3 m/s figure is an estimate that has not been tested, even in simulation.", body)]

# ------------------------------------------------------------------ 12
S += [P("13. What this means for the project", h1),
      P("• Any speed above the wheels' 3.44 m/s <b>has to come from the legs sweeping backward while the wheels roll</b>.<br/>"
        "• A policy trained with its wheels locked cannot use this at all. The idea becomes available only once the wheels are free again.<br/>"
        "• While a foot is on the ground, the wheel should spin so that its rim speed equals V − s. That is the target to reward in "
        "the next stage.<br/>"
        "• A realistic target is somewhere between 6.9 m/s (the 2v case) and the 9.3 m/s estimate. Each would need testing.<br/>"
        "• <b>Limit the turn rate at speed.</b> Rolling over is the first thing to go wrong, at roughly V × ω above 5.5 m/s² for the empty robot and 4.7 m/s² with the payload. "
        "A cap such as ω ≤ 5 ÷ V rad/s, or a penalty near that line, would keep the robot inside it."),
      Spacer(1, 4)]

# ------------------------------------------------------------------ appendix
app = [[P("Number", cellb), P("Value", cellb), P("Where it comes from", cellb)],
       [P("Wheel radius", cell), P("0.086 m", cell), P("DHAV1W_WHEEL_RADIUS in dhav1w_constants.py", cell)],
       [P("Wheel top speed", cell), P("40 rad/s", cell), P("WHEEL_MAX_SPEED in dhav1w_constants.py (45 rad/s is the zero-force speed, not reachable)", cell)],
       [P("Thigh length", cell), P("0.25 m", cell), P("calf joint position in dhav1w.xml", cell)],
       [P("Knee to axle", cell), P("0.221 m", cell), P("axle site position in dhav1w.xml", cell)],
       [P("Hip / thigh top speed", cell), P("19.03 rad/s", cell), P("HIP_NO_LOAD_SPEED in dhav1w_constants.py", cell)],
       [P("Knee top speed", cell), P("9.52 rad/s", cell), P("KNEE_NO_LOAD_SPEED in dhav1w_constants.py", cell)],
       [P("Best legs-only speed", cell), P("5.85 m/s", cell), P("our trained policy, evaluated in simulation, wheels locked", cell)],
       [P("Mass, centre of mass, wheel positions", cell), P("22.9 kg, 0.354 m, 0.537 × 0.395 m", cell), P("computed with MuJoCo from the model in its default standing pose (hips 0, thighs 0.65 / 0.87, calves −1.44 / −1.375, base height 0.4405 m)", cell)],
       [P("Friction coefficient", cell), P("0.6", cell), P("FULL_COLLISION in dhav1w_constants.py. The task statement says real friction is unknown.", cell)],
       [P("Sideways shove", cell), P("250 N for 0.1 s", cell), P("the task statement (operating conditions)", cell)],
       [P("Payload", cell), P("10 kg at 0.10 m above the base", cell), P("task statement (10 kg minimum); the 0.10 m height is the repo's evaluation default", cell)]]
ta = Table(app, colWidths=[42 * mm, 34 * mm, 94 * mm])
ta.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), PALE), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c5cfd9")),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
S += [KeepTogether([P("Appendix: where the numbers come from", h1), ta])]

def footer(canv, doc):
    canv.saveState(); canv.setFont("DV", 12); canv.setFillColor(colors.HexColor("#7a8794"))
    canv.drawString(20 * mm, 11 * mm, "The speed limit of a robot with wheels on its legs")
    canv.drawRightString(190 * mm, 11 * mm, f"Page {doc.page}")
    canv.restoreState()

doc = SimpleDocTemplate(os.environ.get("PDF_OUT", "robot_speed_limit.pdf"), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                        topMargin=18 * mm, bottomMargin=18 * mm, title="The speed limit of a robot with wheels on its legs",
                        author="")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
print("pdf written")
