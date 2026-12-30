"""
3D Humanoid Modular Robot  (Python + tkinter فقط، من غير أي مكتبة خارجية)

المفاهيم المستخدمة:
  Translation    : انتقال  (الراس يمين/شمال، الجسم فوق/تحت، الدراع اليمين قطري)
  Rotation       : دوران   (الراس حوالين Y، الدراع الشمال حوالين X، اليمين حوالين Z، الرجلين حوالين X)
  Scaling        : تكبير/تصغير (الجسم بيتنفس، قلب الروبوت بينبض)
  Transformation : كل ده بيتجمع في مصفوفة 4x4  (T * R * S)  + هرمية (الساعد بيرث حركة الدراع)
  Animation      : الوقت t بيزيد 60 مرة في الثانية وكل جزء بيحسب حركته منه

تحكم:
  اسحب بالماوس = لف الكاميرا   |   Wheel = Zoom   |   Space = إيقاف/تشغيل   |   R = إعادة ضبط
"""

import math
import tkinter as tk

WIDTH, HEIGHT = 860, 660
FPS = 60
FOCAL = 700          # البعد البؤري للكاميرا (بيتحكم في قوة المنظور)
NEAR = 0.3           # أقرب مسافة قدام الكاميرا بنرسم فيها

# ألوان
METAL = "#cfd8dc"
DARK = "#455a64"
DARK2 = "#263238"
ACCENT = "#ff9800"
BLUE = "#29b6f6"
RED = "#ef5350"
GREEN = "#66bb6a"
OUTLINE = "#10222b"


# ======================================================================
# 1) الرياضيات: مصفوفات التحويل 4x4
# ======================================================================
def identity():
    return [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def translate(x, y, z):
    """Translation: نقل بمقدار (x,y,z)."""
    return [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]]


def scale(sx, sy, sz):
    """Scaling: تكبير/تصغير على كل محور."""
    return [[sx, 0, 0, 0], [0, sy, 0, 0], [0, 0, sz, 0], [0, 0, 0, 1]]


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return [[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]]


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]]


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def rotation(rx, ry, rz):
    """Rotation: دوران حوالين X ثم Y ثم Z."""
    return mul(rot_z(rz), mul(rot_y(ry), rot_x(rx)))


def mul(a, b):
    """ضرب مصفوفتين = دمج تحويلين في تحويل واحد (Transformation)."""
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def apply(m, p):
    """تطبيق المصفوفة على نقطة (x,y,z)."""
    x, y, z = p
    return (m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
            m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
            m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3])


def apply_dir(m, d):
    """تطبيق الدوران بس (من غير انتقال) على اتجاه، زي اتجاه عمودي على وش."""
    x, y, z = d
    return (m[0][0] * x + m[0][1] * y + m[0][2] * z,
            m[1][0] * x + m[1][1] * y + m[1][2] * z,
            m[2][0] * x + m[2][1] * y + m[2][2] * z)


def normalize(v):
    length = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / length, v[1] / length, v[2] / length)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def project(p):
    """المنظور: النقطة البعيدة (z كبير) بتقرب من نص الشاشة فتبان أصغر."""
    x, y, z = p
    return (WIDTH / 2 + FOCAL * x / z, HEIGHT / 2 - FOCAL * y / z)


def shade(hex_color, k):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)))


LIGHT = normalize((0.4, 0.9, -0.6))   # اتجاه الإضاءة

# أوجه المكعب: (اتجاه العمودي، أرقام الأركان الأربعة)
# رقم الركن = (x<<2) | (y<<1) | z  حيث كل بت 0 = سالب و 1 = موجب
FACES = [
    ((1, 0, 0), (4, 6, 7, 5)),
    ((-1, 0, 0), (0, 2, 3, 1)),
    ((0, 1, 0), (2, 6, 7, 3)),
    ((0, -1, 0), (0, 4, 5, 1)),
    ((0, 0, 1), (1, 5, 7, 3)),
    ((0, 0, -1), (0, 4, 6, 2)),
]


# ======================================================================
# 2) المجسم والـ Node (هرمية التحويلات)
# ======================================================================
class Box:
    """متوازي مستطيلات: الحجم + الإزاحة عن نقطة الـ Node."""

    def __init__(self, size, offset, color, bias=0.0, emissive=False):
        sx, sy, sz = size
        ox, oy, oz = offset
        self.corners = [(ox + (0.5 if i & 4 else -0.5) * sx,
                         oy + (0.5 if i & 2 else -0.5) * sy,
                         oz + (0.5 if i & 1 else -0.5) * sz) for i in range(8)]
        self.color = color
        self.bias = bias            # للتفاصيل الصغيرة: بتتأكد إنها تترسم فوق الوش اللي تحتها
        self.emissive = emissive    # منور بنفسه (من غير تظليل)

    def emit(self, world, total, out):
        cam = [apply(total, c) for c in self.corners]
        for normal, idx in FACES:
            pts = [cam[i] for i in idx]
            if any(p[2] < NEAR for p in pts):
                continue
            cx = sum(p[0] for p in pts) / 4
            cy = sum(p[1] for p in pts) / 4
            cz = sum(p[2] for p in pts) / 4
            # Back-face culling: الوش اللي ضهره للكاميرا منرسموش
            n_cam = normalize(apply_dir(total, normal))
            if dot(n_cam, (cx, cy, cz)) >= 0:
                continue
            if self.emissive:
                col = self.color
            else:
                n_world = normalize(apply_dir(world, normal))
                col = shade(self.color, 0.4 + 0.75 * max(0.0, dot(n_world, LIGHT)))
            flat = []
            for p in pts:
                sx, sy = project(p)
                flat += [sx, sy]
            out.append((cz - self.bias, flat, col))


class Node:
    """
    نقطة في الهرم: ليها Translation + Rotation + Scale خاصين بيها.
    الأبناء (children) بيتحركوا مع الأب، زي الساعد مع الدراع.
    """

    def __init__(self, pos=(0, 0, 0)):
        self.pos = list(pos)
        self.rot = [0.0, 0.0, 0.0]
        self.scale = [1.0, 1.0, 1.0]
        self.boxes = []
        self.children = []

    def box(self, size, offset, color, **kw):
        b = Box(size, offset, color, **kw)
        self.boxes.append(b)
        return b

    def add(self, node):
        self.children.append(node)
        return node

    def local(self):
        """المصفوفة المحلية = T * R * S"""
        return mul(translate(*self.pos), mul(rotation(*self.rot), scale(*self.scale)))

    def collect(self, parent_world, view, out):
        world = mul(parent_world, self.local())     # تحويل الأب × تحويلي أنا
        total = mul(view, world)                    # + الكاميرا
        for b in self.boxes:
            b.emit(world, total, out)
        for ch in self.children:
            ch.collect(world, view, out)


# ======================================================================
# 3) أجزاء الروبوت (كل جزء كلاس منفصل بحركته)
# ======================================================================
class RobotPart:
    shadow_r = 0.8
    label = ""

    def __init__(self):
        self.root = Node()
        self.build()

    def build(self):
        raise NotImplementedError

    def update(self, t):
        raise NotImplementedError


class Head(RobotPart):
    label = "Head   : Translation X + Rotation Y"
    shadow_r = 0.7

    def build(self):
        r = self.root
        r.box((1.3, 1.1, 1.1), (0, 0, 0), METAL)
        r.box((1.0, 0.5, 0.06), (0, 0.05, -0.56), DARK2, bias=0.4)
        r.box((0.22, 0.22, 0.08), (-0.27, 0.05, -0.58), BLUE, bias=0.6, emissive=True)
        r.box((0.22, 0.22, 0.08), (0.27, 0.05, -0.58), BLUE, bias=0.6, emissive=True)
        r.box((0.16, 0.34, 0.4), (-0.73, 0, 0), ACCENT, bias=0.3)
        r.box((0.16, 0.34, 0.4), (0.73, 0, 0), ACCENT, bias=0.3)
        r.box((0.07, 0.35, 0.07), (0, 0.72, 0), DARK, bias=0.3)
        r.box((0.18, 0.18, 0.18), (0, 0.97, 0), RED, bias=0.3, emissive=True)

    def update(self, t):
        r = self.root
        r.pos = [0.8 * math.sin(2 * t), 5.4, 0]         # Translation: يمين/شمال
        r.rot[1] = 0.6 * math.sin(3 * t)                # Rotation: الراس بتلف


class Neck(RobotPart):
    label = "Neck   : Translation Y"
    shadow_r = 0.3

    def build(self):
        self.root.box((0.4, 0.4, 0.4), (0, 0, 0), DARK2)
        self.root.box((0.46, 0.07, 0.46), (0, 0.08, 0), METAL, bias=0.3)
        self.root.box((0.46, 0.07, 0.46), (0, -0.08, 0), METAL, bias=0.3)

    def update(self, t):
        self.root.pos = [0, 4.72 + 0.15 * math.sin(1.5 * t + 0.5), 0]


class Torso(RobotPart):
    label = "Torso  : Translation Y + Scaling (تنفس)"
    shadow_r = 1.2

    def build(self):
        r = self.root
        r.box((2.0, 2.0, 1.1), (0, 0, 0), METAL)
        r.box((1.4, 0.9, 0.06), (0, 0.45, -0.56), DARK2, bias=0.4)
        for k in range(3):                                           # فتحات تهوية
            r.box((1.2, 0.07, 0.06), (0, -0.3 - 0.2 * k, -0.56), DARK, bias=0.4)
        r.box((2.06, 0.3, 1.16), (0, -0.85, 0), ACCENT, bias=0.5)    # الحزام
        r.box((0.3, 0.2, 0.08), (0, -0.85, -0.62), METAL, bias=0.7)  # إبزيم
        r.box((0.14, 0.14, 0.06), (-0.8, 0.8, -0.56), RED, bias=0.5, emissive=True)
        r.box((0.14, 0.14, 0.06), (0.8, 0.8, -0.56), GREEN, bias=0.5, emissive=True)
        self.core = r.add(Node((0, 0.45, -0.6)))                     # قلب الروبوت
        self.core_box = self.core.box((0.5, 0.5, 0.1), (0, 0, 0), BLUE, bias=0.8, emissive=True)

    def update(self, t):
        r = self.root
        r.pos = [0, 3.5 + 0.3 * math.sin(1.5 * t), 0]    # Translation: فوق/تحت
        s = 1 + 0.05 * math.sin(4 * t)
        r.scale = [s, s, s]                              # Scaling: تنفس خفيف
        p = 0.5 + 0.5 * math.sin(6 * t)
        k = 1 + 0.4 * p
        self.core.scale = [k, k, k]                      # Scaling: النبض
        g = int(150 + 105 * p)
        self.core_box.color = "#%02x%02x%02x" % (40, g, 255)


class Arm(RobotPart):
    shadow_r = 0.5

    def __init__(self, x):
        self.x = x
        super().__init__()

    def build(self):
        r = self.root
        r.box((0.62, 0.62, 0.62), (0, 0, 0), DARK, bias=0.3)                # الكتف
        r.box((0.5, 1.0, 0.5), (0, -0.5, 0), METAL)                         # الدراع العلوي
        self.elbow = r.add(Node((0, -1.0, 0)))                              # الكوع (ابن الكتف)
        self.elbow.box((0.5, 0.5, 0.5), (0, 0, 0), ACCENT, bias=0.3)
        self.elbow.box((0.44, 0.9, 0.44), (0, -0.45, 0), METAL)             # الساعد
        self.elbow.box((0.5, 0.4, 0.5), (0, -1.1, 0), DARK, bias=0.3)       # الإيد


class LeftArm(Arm):
    label = "L-Arm  : Rotation X (كتف + كوع)"

    def update(self, t):
        self.root.pos = [self.x, 4.2, 0]
        self.root.rot[0] = 0.9 * math.sin(2 * t)                  # Rotation: الكتف
        self.elbow.rot[0] = 0.4 + 0.4 * math.sin(2 * t - 1.0)     # الكوع بيرث حركة الكتف


class RightArm(Arm):
    label = "R-Arm  : Translation قطري + Rotation Z"

    def update(self, t):
        s = math.sin(2 * t)
        self.root.pos = [self.x + 0.5 * s, 4.2 + 0.5 * s, 0]      # Translation: قطري
        self.root.rot[2] = 0.7 * s                                # Rotation: بيتفتح للجنب
        self.elbow.rot[0] = 0.4 + 0.4 * math.sin(3 * t)


class Leg(RobotPart):
    label = "Legs   : Rotation X عكس بعض + ركبة"
    shadow_r = 0.6

    def __init__(self, x, phase):
        self.x = x
        self.phase = phase
        super().__init__()

    def build(self):
        r = self.root
        r.box((0.6, 0.6, 0.6), (0, 0, 0), DARK, bias=0.3)                    # الحوض
        r.box((0.7, 1.0, 0.7), (0, -0.5, 0), METAL)                          # الفخذ
        self.knee = r.add(Node((0, -1.0, 0)))                                # الركبة (ابن الحوض)
        self.knee.box((0.55, 0.55, 0.55), (0, 0, 0), ACCENT, bias=0.3)
        self.knee.box((0.62, 0.9, 0.62), (0, -0.45, 0), METAL)               # الساق
        self.knee.box((0.8, 0.25, 1.15), (0, -1.025, -0.2), DARK, bias=0.1)  # القدم

    def update(self, t):
        a = 3 * t + self.phase
        self.root.pos = [self.x, 2.2, 0]
        self.root.rot[0] = 0.6 * math.sin(a)                       # Rotation: الرجل لقدام/ورا
        self.knee.rot[0] = -0.5 * (0.5 + 0.5 * math.sin(a - 1.0))  # الركبة بتتني لورا


class Robot:
    def __init__(self):
        self.parts = [
            Leg(-0.55, 0.0), Leg(0.55, math.pi),
            Torso(), Neck(), Head(),
            LeftArm(-1.5), RightArm(1.5),
        ]

    def update(self, t):
        for p in self.parts:
            p.update(t)

    def collect(self, view, out):
        ident = identity()
        for p in self.parts:
            p.root.collect(ident, view, out)


# ======================================================================
# 4) النافذة والكاميرا والحلقة
# ======================================================================
class App:
    def __init__(self, root):
        self.root = root
        root.title("3D Humanoid Modular Robot")
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, highlightthickness=0)
        self.canvas.pack()
        self.robot = Robot()
        self.t = 0.0
        self.running = True
        self.reset_camera()
        self.draw_static()

        root.bind("<space>", lambda e: self.toggle())
        root.bind("r", lambda e: self.reset())
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<MouseWheel>", self.on_wheel)                          # Windows / Mac
        self.canvas.bind("<Button-4>", lambda e: self.zoom(-0.8))                # Linux
        self.canvas.bind("<Button-5>", lambda e: self.zoom(0.8))
        self.loop()

    # ---------- الكاميرا ----------
    def reset_camera(self):
        self.yaw, self.pitch, self.dist = 0.5, 0.3, 13.0
        self.target_y = 2.9

    def view_matrix(self):
        """
        View = ابعد للخلف * دوران البيتش * دوران اليو * رجّع الهدف للمركز
        يعني الكاميرا بتلف حوالين الروبوت.
        """
        return mul(translate(0, 0, self.dist),
                   mul(rot_x(-self.pitch),
                       mul(rot_y(self.yaw), translate(0, -self.target_y, 0))))

    def on_press(self, e):
        self.last = (e.x, e.y)

    def on_drag(self, e):
        dx, dy = e.x - self.last[0], e.y - self.last[1]
        self.last = (e.x, e.y)
        self.yaw += dx * 0.01
        self.pitch = max(-0.2, min(1.4, self.pitch + dy * 0.01))

    def on_wheel(self, e):
        self.zoom(-0.8 if e.delta > 0 else 0.8)

    def zoom(self, d):
        self.dist = max(7.0, min(22.0, self.dist + d))

    def toggle(self):
        self.running = not self.running

    def reset(self):
        self.t = 0.0
        self.reset_camera()

    # ---------- الرسم ----------
    def draw_static(self):
        c = self.canvas
        top, bottom = (15, 32, 39), (44, 83, 100)
        for y in range(0, HEIGHT, 4):
            k = y / HEIGHT
            col = tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3))
            c.create_rectangle(0, y, WIDTH, y + 4, fill="#%02x%02x%02x" % col, outline="")
        legend = ["Concepts used on each part:", ""] + [p.label for p in self.robot.parts]
        legend += ["Core   : Scaling (نبض)", "كل جزء = مصفوفة  T * R * S  وبتتجمع مع الأب"]
        c.create_text(14, 12, anchor="nw", fill="#b0bec5", font=("Consolas", 9),
                      text="\n".join(legend))
        c.create_text(WIDTH / 2, HEIGHT - 14, fill="#b0bec5", font=("Arial", 10),
                      text="Drag = Rotate camera   |   Wheel = Zoom   |   Space = Pause/Play   |   R = Reset")

    def clip_line(self, a, b):
        """قص الخط عند أقرب مسافة للكاميرا عشان مايبوظش المنظور."""
        if a[2] < NEAR and b[2] < NEAR:
            return None
        if a[2] < NEAR:
            k = (NEAR - a[2]) / (b[2] - a[2])
            a = tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
        elif b[2] < NEAR:
            k = (NEAR - b[2]) / (a[2] - b[2])
            b = tuple(b[i] + (a[i] - b[i]) * k for i in range(3))
        return a, b

    def draw_floor(self, view):
        c = self.canvas
        n = 6
        for i in range(-n, n + 1):
            for p1, p2 in (((i, 0, -n), (i, 0, n)), ((-n, 0, i), (n, 0, i))):
                seg = self.clip_line(apply(view, p1), apply(view, p2))
                if seg:
                    (x1, y1), (x2, y2) = project(seg[0]), project(seg[1])
                    c.create_line(x1, y1, x2, y2, fill="#2f5566", tags="scene")

    def draw_shadows(self, view):
        for part in self.robot.parts:
            x, z = part.root.pos[0], part.root.pos[2]
            pts = []
            ok = True
            for k in range(16):
                a = 2 * math.pi * k / 16
                p = apply(view, (x + part.shadow_r * math.cos(a), 0.01, z + part.shadow_r * math.sin(a)))
                if p[2] < NEAR:
                    ok = False
                    break
                pts += list(project(p))
            if ok:
                self.canvas.create_polygon(pts, fill="#0b1a22", outline="", tags="scene")

    def draw(self):
        c = self.canvas
        c.delete("scene")
        view = self.view_matrix()
        self.draw_floor(view)
        self.draw_shadows(view)
        faces = []
        self.robot.collect(view, faces)
        faces.sort(key=lambda f: f[0], reverse=True)      # الأبعد الأول (Painter's algorithm)
        for _, pts, col in faces:
            c.create_polygon(pts, fill=col, outline=OUTLINE, width=1, tags="scene")

    def loop(self):
        if self.running:
            self.t += 1 / FPS
        self.robot.update(self.t)
        self.draw()
        self.root.after(int(1000 / FPS), self.loop)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()