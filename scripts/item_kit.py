# -*- coding: utf-8 -*-
"""v10 物品库 · 体素精修工具 item_kit
=====================================
Tiny voxel-modelling extension on top of classroom_kit.MeshBuilder (px units, 1 px = 0.05625 m,
z up, front = -Y).

VoxBuilder keeps the classic MeshBuilder.box() (crisp axis-aligned blocks, optional per-face
materials and optional rotation) and adds a small family of *pixel-art solid* generators:

    vdisc(cx, cy, z0, z1, rx, ry, mat, v, hole=(hx, hy))   pixel ellipse column (or annulus)
    vring(...)                                             convenience wrapper for vdisc(hole)
    vrrect(cx, cy, z0, z1, w, d, r, mat, v)                pixel rounded-rectangle column
    vpillow(...)                                           plump rounded pillow slab (bulged profile)
    vell(cx, cy, cz, rx, ry, rz, mat, v)                   voxel ellipsoid (stacked pixel ellipses)
    vlathe(cx, cy, profile, mat, v)                        stacked (z, r) profile → pixel rings

Every generator works in a grid of size `v` px anchored at the shape centre, merging each
horizontal row into one box (so a disc is ~2·r/v boxes per layer, not one box per voxel) and
applies the builder's current transform frame (see `with b.frame(M): ...`).  Frames accept the
4×4 px-space matrix helpers T(), RX(), RY(), RZ() below — used for tilted leaves, petals, clock
ticks, leaning books, etc.
"""
import math
from contextlib import contextmanager

from mathutils import Matrix, Vector

from classroom_kit import MeshBuilder, FACE_KEYS, FACE_VERTS, U


# ----------------------------------------------------------------------------
# px-space 4×4 matrix helpers
# ----------------------------------------------------------------------------
def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def RX(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def RY(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def RZ(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def ramp(hexcol, hi=0.22, lo=0.15):
    """3-tone material ramp (light, base, dark) from one hex colour — import from here or
    build locally with classroom_kit.lighten / darken."""
    from classroom_kit import lighten, darken
    return lighten(hexcol, hi), hexcol, darken(hexcol, lo)


# ----------------------------------------------------------------------------
# VoxBuilder
# ----------------------------------------------------------------------------
class VoxBuilder(MeshBuilder):
    def __init__(self, name):
        super().__init__(name)
        self.xf = None

    # -- transform frames -----------------------------------------------------
    @contextmanager
    def frame(self, m):
        old = self.xf
        self.xf = m if old is None else (old @ m)
        try:
            yield self
        finally:
            self.xf = old

    # -- raw box (same contract as MeshBuilder.box, honours self.xf) ----------
    def box(self, mn, mx, mat, weight=None, faces=None, rot=None):
        mn = Vector(mn)
        mx = Vector(mx)
        for i in range(3):
            assert mx[i] > mn[i], (self.name, mn[:], mx[:])
        ctr = (mn + mx) * 0.5
        rmat = Matrix.Rotation(math.radians(rot[1]), 3, rot[0].upper()) if rot else None
        base = len(self.verts)
        for i in range(8):
            v = Vector((mx.x if i & 1 else mn.x, mx.y if i & 2 else mn.y, mx.z if i & 4 else mn.z))
            if rmat is not None:
                v = rmat @ (v - ctr) + ctr
            if self.xf is not None:
                v = self.xf @ v
            self.verts.append(tuple(v * U))
            self.vweights.append(weight)
        for fk in FACE_KEYS:
            m = (faces or {}).get(fk, mat)
            self.faces.append(tuple(base + i for i in FACE_VERTS[fk]))
            self.fmats.append(self._mi(m))

    # -- pixel row-run scan ---------------------------------------------------
    @staticmethod
    def _runs_factory(cx, v, n, inside):
        """Return [(i0, i1)] merged runs of grid cells i in [-n, n) with inside(i)."""
        runs = []
        start = None
        for i in range(-n, n):
            if inside(i):
                if start is None:
                    start = i
            elif start is not None:
                runs.append((start, i))
                start = None
        if start is not None:
            runs.append((start, n))
        return runs

    # -- pixel ellipse column --------------------------------------------------
    def _ell_rows(self, cx, cy, rx, ry, v, hole=None):
        if rx <= 0 or ry <= 0:
            return []
        nx = int(math.ceil(rx / v - 0.5))
        ny = int(math.ceil(ry / v - 0.5))
        rows = []
        for j in range(-ny, ny):
            yc = (j + 0.5) * v
            ty = yc / ry
            if ty * ty > 1.0 + 1e-9:
                continue
            half = rx * math.sqrt(max(0.0, 1.0 - ty * ty))
            ni = int(math.floor(half / v - 0.5 + 1e-9))
            if ni < 0:
                continue
            if hole is None:
                runs = [(-ni - 1, ni + 1)]
            else:
                hx, hy = hole
                if hy is None:
                    hy = hx

                def inside(i, yc=yc):
                    xc = (i + 0.5) * v
                    return not ((xc / hx) ** 2 + (yc / hy) ** 2 < 1.0 - 1e-9)

                runs = self._runs_factory(cx, v, ni + 1, inside)
            y0 = cy + j * v
            y1 = y0 + v
            for i0, i1 in runs:
                rows.append((cx + i0 * v, cx + i1 * v, y0, y1))
        return rows

    def vdisc(self, cx, cy, z0, z1, rx, ry=None, mat=None, v=0.25, hole=None):
        ry = rx if ry is None else ry
        for (x0, x1, y0, y1) in self._ell_rows(cx, cy, rx, ry, v, hole):
            self.box((x0, y0, z0), (x1, y1, z1), mat)

    def vring(self, cx, cy, z0, z1, rx, ry=None, rx_in=None, ry_in=None, mat=None, v=0.25):
        ry = rx if ry is None else ry
        rx_in = rx_in if rx_in is not None else rx * 0.75
        ry_in = ry_in if ry_in is not None else ry * 0.75
        self.vdisc(cx, cy, z0, z1, rx, ry, mat, v, hole=(rx_in, ry_in))

    # -- pixel rounded-rectangle column ---------------------------------------
    def _rr_rows(self, cx, cy, w, d, r, v):
        hx = w * 0.5
        hy = d * 0.5
        if hx <= 0 or hy <= 0:
            return []
        nx = int(math.ceil(hx / v - 0.5 + 1e-9))
        ny = int(math.ceil(hy / v - 0.5 + 1e-9))
        r = max(0.0, min(r, hx, hy))
        ix = max(hx - r, 0.0)
        iy = max(hy - r, 0.0)
        r2 = r * r + 1e-9
        rows = []
        for j in range(-ny, ny):
            yc = (j + 0.5) * v
            if abs(yc) > hy + 1e-9:
                continue
            dy = max(abs(yc) - iy, 0.0)
            runs = []
            start = None
            for i in range(-nx, nx):
                xc = (i + 0.5) * v
                dx = max(abs(xc) - ix, 0.0)
                ok = abs(xc) <= hx + 1e-9 and (dx * dx + dy * dy) <= r2
                if ok and start is None:
                    start = i
                elif not ok and start is not None:
                    runs.append((start, i))
                    start = None
            if start is not None:
                runs.append((start, nx))
            y0 = cy + j * v
            for i0, i1 in runs:
                rows.append((cx + i0 * v, cx + i1 * v, y0, y0 + v))
        return rows

    def vrrect(self, cx, cy, z0, z1, w, d, r, mat, v=0.25):
        for (x0, x1, y0, y1) in self._rr_rows(cx, cy, w, d, r, v):
            self.box((x0, y0, z0), (x1, y1, z1), mat)

    def vpillow(self, cx, cy, z0, z1, w, d, r, mat, v=0.25, p=4.0, fmin=0.22):
        """Plump slab: rounded-rect cross-section that bulges in the middle and tapers at the top
        and bottom face (superellipse profile |t|^p)."""
        H = z1 - z0
        n = max(2, int(round(H / v)))
        dz = H / n
        for k in range(n):
            t = ((k + 0.5) * dz - H * 0.5) / (H * 0.5)
            f = max(fmin, (1.0 - abs(t) ** p) ** (1.0 / p))
            self.vrrect(cx, cy, z0 + k * dz, z0 + (k + 1) * dz, w * f, d * f, max(r * f, 0.0), mat, v)

    # -- voxel ellipsoid --------------------------------------------------------
    def vell(self, cx, cy, cz, rx, ry, rz, mat, v=0.25):
        n = max(2, int(round(2.0 * rz / v)))
        dz = 2.0 * rz / n
        for k in range(n):
            zc = cz - rz + (k + 0.5) * dz
            t = (zc - cz) / rz
            f2 = 1.0 - t * t
            if f2 <= 0.03:
                continue
            f = math.sqrt(f2)
            self.vdisc(cx, cy, zc - dz * 0.5, zc + dz * 0.5, rx * f, ry * f, mat, v)

    # -- lathe: stacked (z, r) profile → pixel rings ----------------------------
    def vlathe(self, cx, cy, profile, mat, v=0.25, ry_scale=1.0, hole_at=None):
        """profile: [(z, r), ...] bottom → top. Each segment is sliced into layers ≤ v high and
        drawn as a pixel disc with linearly interpolated radius. `hole_at` optional (z, r_in) makes
        the part above z hollow with inner radius r_in."""
        for (za, ra), (zb, rb) in zip(profile[:-1], profile[1:]):
            assert zb > za, (self.name, "vlathe profile must ascend", za, zb)
            h = zb - za
            n = max(1, int(math.ceil(h / v - 1e-9)))
            for k in range(n):
                z0 = za + h * k / n
                z1 = za + h * (k + 1) / n
                f = (k + 0.5) / n
                r = ra + (rb - ra) * f
                if hole_at is not None and z0 >= hole_at[0] - 1e-9:
                    hx = hole_at[1]
                    self.vdisc(cx, cy, z0, z1, r, r * ry_scale, mat, v, hole=(hx, hx * ry_scale))
                else:
                    self.vdisc(cx, cy, z0, z1, r, r * ry_scale, mat, v)