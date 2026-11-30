"""Build the Group 5 traffic light (semaforo) as low-poly OBJ/MTL files.

Same conventions as the other models in modelos3d:
- 1 unit = 1 grid cell, base at Y = 0, footprint inside +/-0.46.
- Triangles only, every face with v/vt/vn.
- Split into layers drawn with the same matrix:
    semaforo.obj             fixed colors (pole, arm, housing, visors)
    semaforo_glow.obj        cyan accents (Ke > 0, always lit)
    semaforo_rojo_body.obj   red lenses, material "body": the code picks the color
    semaforo_verde_body.obj  green lenses, material "body"

The signal hangs over the middle of the cell from a pole on the +X edge, with
red over green on all four sides, so it reads the same from any camera angle.
"""
import math
import os
import sys

OUT = sys.argv[1]

MATERIALS = {
    # name: (Kd, Ke)
    "tower_dark": ((0.07, 0.075, 0.085), (0, 0, 0)),
    "tower_panel": ((0.11, 0.115, 0.13), (0, 0, 0)),
    "trim_black": ((0.02, 0.02, 0.025), (0, 0, 0)),
    "signal_glow": ((0.3, 0.85, 1.0), (0.9, 2.55, 3.0)),
    "body": ((0.5, 0.5, 0.5), (0, 0, 0)),
}


class Mesh:
    def __init__(self):
        self.tris = []  # (material, (p0, p1, p2), normal)

    def quad(self, mat, a, b, c, d, n):
        self.tri(mat, a, b, c, n)
        self.tri(mat, a, c, d, n)

    def tri(self, mat, a, b, c, n):
        # Keep the winding counter-clockwise when seen from outside.
        e1 = [b[i] - a[i] for i in range(3)]
        e2 = [c[i] - a[i] for i in range(3)]
        cross = (e1[1] * e2[2] - e1[2] * e2[1],
                 e1[2] * e2[0] - e1[0] * e2[2],
                 e1[0] * e2[1] - e1[1] * e2[0])
        if sum(cross[i] * n[i] for i in range(3)) < 0:
            b, c = c, b
        self.tris.append((mat, (a, b, c), n))

    def box(self, mat, center, size):
        cx, cy, cz = center
        hx, hy, hz = (s / 2 for s in size)
        x0, x1, y0, y1, z0, z1 = cx - hx, cx + hx, cy - hy, cy + hy, cz - hz, cz + hz
        self.quad(mat, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (1, 0, 0))
        self.quad(mat, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0))
        self.quad(mat, (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (0, 1, 0))
        self.quad(mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0))
        self.quad(mat, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1))
        self.quad(mat, (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (0, 0, -1))

    def prism(self, mat, center, radius, length, axis, sides=8):
        """Octagonal cylinder along an axis, centered on `center`."""
        def point(angle, offset):
            u, v = radius * math.cos(angle), radius * math.sin(angle)
            x, y, z = center
            if axis == "y":
                return (x + u, y + offset, z + v)
            if axis == "x":
                return (x + offset, y + u, z + v)
            return (x + u, y + v, z + offset)

        def direction(angle):
            u, v = math.cos(angle), math.sin(angle)
            return {"y": (u, 0, v), "x": (0, u, v), "z": (u, v, 0)}[axis]

        h = length / 2
        axis_n = {"y": (0, 1, 0), "x": (1, 0, 0), "z": (0, 0, 1)}[axis]
        cap_hi = tuple(center[i] + axis_n[i] * h for i in range(3))
        cap_lo = tuple(center[i] - axis_n[i] * h for i in range(3))
        step = 2 * math.pi / sides
        for k in range(sides):
            a0, a1 = (k + 0.5) * step, (k + 1.5) * step
            mid = (k + 1) * step
            self.quad(mat, point(a0, -h), point(a1, -h), point(a1, h), point(a0, h), direction(mid))
            self.tri(mat, cap_hi, point(a0, h), point(a1, h), axis_n)
            self.tri(mat, cap_lo, point(a1, -h), point(a0, -h), tuple(-c for c in axis_n))


# --- Geometry -----------------------------------------------------------------
POLE_X = 0.40          # pole stands on the +X edge of the cell
ARM_Y = 1.38
HOUSING_Y = (0.86, 1.30)
HOUSING_W = 0.26
LAMPS = {"rojo": 1.19, "verde": 0.97}   # red over green
LENS_R = 0.072

base, glow = Mesh(), Mesh()
lenses = {name: Mesh() for name in LAMPS}

base.prism("tower_panel", (POLE_X, 0.03, 0.0), 0.055, 0.06, "y")           # footing
base.prism("tower_dark", (POLE_X, 0.72, 0.0), 0.032, 1.40, "y")           # pole
base.box("tower_dark", (POLE_X / 2, ARM_Y, 0.0), (POLE_X + 0.04, 0.045, 0.045))  # arm
base.box("tower_dark", (0.0, (HOUSING_Y[1] + ARM_Y) / 2, 0.0), (0.04, ARM_Y - HOUSING_Y[1], 0.04))  # hanger
housing_h = HOUSING_Y[1] - HOUSING_Y[0]
base.box("tower_panel", (0.0, sum(HOUSING_Y) / 2, 0.0), (HOUSING_W, housing_h, HOUSING_W))

face = HOUSING_W / 2
for (nx, nz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    for name, y in LAMPS.items():
        # Lens: a short octagonal prism sticking out of the housing.
        depth = 0.014
        center = (nx * (face + depth / 2), y, nz * (face + depth / 2))
        lenses[name].prism("body", center, LENS_R, depth, "x" if nx else "z")
        # Visor over each lens.
        vis_len = 0.06
        vcenter = (nx * (face + vis_len / 2), y + LENS_R + 0.012, nz * (face + vis_len / 2))
        vsize = (vis_len, 0.012, 2 * LENS_R + 0.02) if nx else (2 * LENS_R + 0.02, 0.012, vis_len)
        base.box("trim_black", vcenter, vsize)

# Cyan accents: a band at the top of the housing and a ring on the footing.
glow.box("signal_glow", (0.0, HOUSING_Y[1] - 0.012, 0.0), (HOUSING_W + 0.01, 0.014, HOUSING_W + 0.01))
glow.prism("signal_glow", (POLE_X, 0.065, 0.0), 0.058, 0.012, "y")


# --- Writers ------------------------------------------------------------------
def write(mesh, stem, used):
    with open(os.path.join(OUT, stem + ".mtl"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Grupo 5 - semaforo\n")
        for name in used:
            kd, ke = MATERIALS[name]
            f.write(f"\nnewmtl {name}\nNs 160.000000\nKa 1.000000 1.000000 1.000000\n")
            f.write("Kd {:.6f} {:.6f} {:.6f}\n".format(*kd))
            f.write("Ks 0.500000 0.500000 0.500000\n")
            f.write("Ke {:.6f} {:.6f} {:.6f}\n".format(*ke))
            f.write("Ni 1.500000\nd 1.000000\nillum 2\n")

    verts, vindex, normals, nindex = [], {}, [], {}

    def vid(p):
        key = tuple(round(c, 6) for c in p)
        if key not in vindex:
            vindex[key] = len(verts) + 1
            verts.append(key)
        return vindex[key]

    def nid(n):
        length = math.sqrt(sum(c * c for c in n))
        key = tuple(round(c / length, 6) for c in n)
        if key not in nindex:
            nindex[key] = len(normals) + 1
            normals.append(key)
        return nindex[key]

    faces = {}
    for mat, (a, b, c), n in mesh.tris:
        faces.setdefault(mat, []).append((vid(a), vid(b), vid(c), nid(n)))

    with open(os.path.join(OUT, stem + ".obj"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# Grupo 5 - semaforo\nmtllib {stem}.mtl\no {stem}\n")
        for v in verts:
            f.write("v {:.6f} {:.6f} {:.6f}\n".format(*v))
        f.write("vt 0.000000 0.000000\n")
        for n in normals:
            f.write("vn {:.6f} {:.6f} {:.6f}\n".format(*n))
        for mat in used:
            f.write(f"usemtl {mat}\n")
            for i, j, k, n in faces.get(mat, []):
                f.write(f"f {i}/1/{n} {j}/1/{n} {k}/1/{n}\n")
    return len(mesh.tris)


os.makedirs(OUT, exist_ok=True)
counts = {
    "semaforo": write(base, "semaforo", ["tower_dark", "tower_panel", "trim_black"]),
    "semaforo_glow": write(glow, "semaforo_glow", ["signal_glow"]),
    "semaforo_rojo_body": write(lenses["rojo"], "semaforo_rojo_body", ["body"]),
    "semaforo_verde_body": write(lenses["verde"], "semaforo_verde_body", ["body"]),
}
print(counts, "total", sum(counts.values()))
