"""Clay for Blender: simple shapes that melt into each other, are cut and coloured, and become ONE smooth body. Our own code, no picture AI.

    c = Clay((-.2, -.2, -.3), (.2, .2, .3), .002)            the block of space and how fine it is (metres)
    c.ball((0, 0, 0), (.1, .12, .1), SKIN)                   egg; r as a number = ball; rot=(x, y, z) degrees
    c.limb((0, 0, 0), (.1, 0, 0), .02, .01, SKIN, melt=.02)  bone with two thicknesses; c.string([...points], [...radii], COL) = many
    c.box((0, 0, 0), (.1, .02, .1), SKIN, round=.01)
    cut=True takes away, paint=True only colours. Work from big to small. c.mesh("Head", material)
"""
import math
import bpy
import numpy as np
import openvdb
from mathutils import Euler, Vector


def rgb(h):
    """'#aabbcc' -> what Blender counts with (linear)."""
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v)


class Clay:
    def __init__(self, lo, hi, vox=.003, reach=.045):
        """reach: the biggest melt you will use (smaller = faster; hair .006)."""
        self.reach = reach
        self.lo, self.vox = np.array(lo, np.float32), vox
        n = np.ceil((np.array(hi) - np.array(lo)) / vox).astype(int) + 1
        self.D = np.full(n, 9e2 * vox, np.float32)
        self.C = np.zeros((*n, 3), np.float32)
        self.ax = [self.lo[i] + np.arange(n[i], dtype=np.float32) * vox for i in range(3)]

    def _box(self, a, b, pad):
        s = []
        for i in range(3):
            k0 = max(0, int((a[i] - pad - self.lo[i]) / self.vox))
            k1 = min(len(self.ax[i]), int((b[i] + pad - self.lo[i]) / self.vox) + 2)
            if k1 <= k0:
                return None, None
            s.append(slice(k0, k1))
        return tuple(s), np.meshgrid(*(self.ax[i][s[i]] for i in range(3)), indexing="ij", sparse=True)

    def _put(self, s, d, col, melt, cut, paint):
        D, k = self.D[s].copy(), max(melt, 1e-5)
        col = np.array(rgb(col) if isinstance(col, str) else (col or (0, 0, 0)), np.float32)
        if paint:
            w = np.clip(.5 - d / k, 0, 1)[..., None]
            self.C[s] = self.C[s] * (1 - w) + col * w
            return
        if cut:
            if col.any():
                w = np.clip(.5 - (d - self.vox) / (3 * self.vox), 0, 1)[..., None]
                self.C[s] = self.C[s] * (1 - w) + col * w
            h = np.clip(.5 - .5 * (D + d) / k, 0, 1)
            self.D[s] = D * (1 - h) - d * h + k * h * (1 - h)
            return
        h = np.clip(.5 + .5 * (D - d) / k, 0, 1)
        self.D[s] = D * (1 - h) + d * h - k * h * (1 - h)
        w = np.clip(.5 + .5 * (D - d) / max(min(k, .008), self.vox), 0, 1)[..., None]
        self.C[s] = self.C[s] * (1 - w) + col * w

    def ball(self, at, r, col=None, melt=.0, cut=False, paint=False, rot=None):
        r = np.array([r] * 3 if np.isscalar(r) else r, np.float32)
        R = max(r) if rot else r
        at = np.array(at, np.float32)
        s, g = self._box(at - R, at + R, (melt if cut or paint else max(melt, self.reach)) + 3 * self.vox)
        if s is None:
            return self
        p = [g[i] - at[i] for i in range(3)]
        if rot:
            m = np.array(Euler([math.radians(a) for a in rot]).to_matrix().transposed())
            p = [m[i, 0] * p[0] + m[i, 1] * p[1] + m[i, 2] * p[2] for i in range(3)]
        k0 = np.sqrt(sum((p[i] / r[i]) ** 2 for i in range(3)))
        k1 = np.sqrt(sum((p[i] / r[i] ** 2) ** 2 for i in range(3)))
        self._put(s, np.where(k1 > 1e-9, k0 * (k0 - 1) / np.maximum(k1, 1e-9), -r.min()), col, melt, cut, paint)
        return self

    def limb(self, a, b, ra, rb=None, col=None, melt=.0, cut=False, paint=False):
        rb = ra if rb is None else rb
        a, b, m = np.array(a, np.float32), np.array(b, np.float32), max(ra, rb)
        s, g = self._box(np.minimum(a, b) - m, np.maximum(a, b) + m, (melt if cut or paint else max(melt, self.reach)) + 3 * self.vox)
        if s is None:
            return self
        d = b - a
        t = np.clip(sum((g[i] - a[i]) * d[i] for i in range(3)) / max(float(d @ d), 1e-12), 0, 1)
        self._put(s, np.sqrt(sum((g[i] - a[i] - t * d[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t), col, melt, cut, paint)
        return self

    def string(self, pts, radii, col=None, melt=.004, fine=4, **k):
        """A smooth line through the points (hair, moustache, cloth fold, finger)."""
        P, R = bend(pts, radii, fine)
        for i in range(len(P) - 1):
            self.limb(P[i], P[i + 1], R[i], R[i + 1], col, melt if i == 0 else min(melt, R[i] * .5), **k)
        return self

    def box(self, at, half, col=None, melt=.0, round=.004, cut=False, paint=False, rot=None):
        h, at = np.array(half, np.float32), np.array(at, np.float32)
        R = np.full(3, np.linalg.norm(h)) if rot else h
        s, g = self._box(at - R, at + R, (melt if cut or paint else max(melt, self.reach)) + 3 * self.vox)
        if s is None:
            return self
        p = [g[i] - at[i] for i in range(3)]
        if rot:
            m = np.array(Euler([math.radians(a) for a in rot]).to_matrix().transposed())
            p = [m[i, 0] * p[0] + m[i, 1] * p[1] + m[i, 2] * p[2] for i in range(3)]
        q = [np.abs(p[i]) - h[i] + round for i in range(3)]
        out = np.sqrt(sum(np.maximum(x, 0) ** 2 for x in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - round
        self._put(s, out, col, melt, cut, paint)
        return self

    def touch(self, x, z):
        """y of the front (the side towards -Y) at this place, or None."""
        i, k = int(round((x - self.lo[0]) / self.vox)), int(round((z - self.lo[2]) / self.vox))
        if not (0 <= i < self.D.shape[0] and 0 <= k < self.D.shape[2]):
            return None
        col = self.D[i, :, k]; j = np.nonzero(col < 0)[0]
        if not len(j):
            return None
        j = j[0]
        return float(self.ax[1][j] - (self.vox * (-col[j] / (col[j - 1] - col[j])) if j else 0))

    def line(self, pts, radii, deep=.5, col=None, melt=.004, proud=False, fine=4):
        """A wrinkle, seam or fold exactly on the front. pts = (x, z). deep = how much of it sinks in; proud=True: stands out instead."""
        P, R = bend([(x, 0, z) for x, z in pts], radii, fine)
        Q = []
        for p, rr in zip(P, R):
            y = self.touch(p[0], p[2])
            if y is not None:
                Q.append(((p[0], y - rr * (1 - 2 * deep) * (1 if not proud else -1), p[2]), rr))
        for (a, ra), (b, rb) in zip(Q, Q[1:]):
            self.limb(a, b, ra, rb, col, melt, cut=not proud)
        return self

    def around(self, turn, z, D=None):
        """The point on the outside at this angle (radians, -pi/2 = front) and height."""
        D = self.D if D is None else D
        k = int(round((z - self.lo[2]) / self.vox)); c, s = math.cos(turn), math.sin(turn)
        for q in np.arange(.40, 0, -self.vox * .5):
            i, j = int(round((c * q - self.lo[0]) / self.vox)), int(round((s * q - self.lo[1]) / self.vox))
            if 0 <= i < D.shape[0] and 0 <= j < D.shape[1] and D[i, j, k] < 0:
                return c * q, s * q, z
        return 0.0, 0.0, z

    def wear(self, on, thick, where, col, round=.003, melt=.0015):
        """A piece of clothing: everything within `thick` of the shape `on` (a copy of c.D) where `where` is negative.
        thick, where and col may be functions of x, y, z (numpy). So folds, hems, open fronts, stripes and checks are sums, not modelling."""
        g = np.meshgrid(*self.ax, indexing="ij", sparse=True)
        val = lambda f: f(*g) if callable(f) else f
        a, b = on - val(thick), val(where)
        h = np.clip(.5 + .5 * (a - b) / round, 0, 1)
        d = (b * (1 - h) + a * h + round * h * (1 - h)).astype(np.float32)
        D = self.D
        h = np.clip(.5 + .5 * (D - d) / melt, 0, 1); w = np.clip(.5 + .5 * (D - d) / self.vox, 0, 1)[..., None].astype(np.float32)
        c = val(col); c = np.array(rgb(c), np.float32) if isinstance(c, str) else np.asarray(c, np.float32)
        self.D = (D * (1 - h) + d * h - melt * h * (1 - h)).astype(np.float32)
        self.C = self.C * (1 - w) + c * w
        return self

    def mesh(self, name, mat=None, parent=None, col=None, smooth=0):
        """One body. Its colours lie in the attribute "Col"."""
        g = openvdb.FloatGrid(9e2 * self.vox)
        g.copyFromArray(np.clip(self.D, -4 * self.vox, 4 * self.vox))
        P, T, Q = g.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        if not len(P):
            raise ValueError(f"{name}: nothing there")
        i = np.clip(np.rint(P).astype(int), 0, np.array(self.D.shape) - 1)
        inside = np.clip(np.rint(P - _slope(self.D, i) * .9).astype(int), 0, np.array(self.D.shape) - 1)
        C = self.C[inside[:, 0], inside[:, 1], inside[:, 2]]
        V = P * self.vox + self.lo
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        n4, n3 = len(Q), len(T)
        loops = np.concatenate([Q[:, ::-1].ravel(), T[:, ::-1].ravel()]) if n3 else Q[:, ::-1].ravel()
        me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype(np.int32))
        me.polygons.add(n4 + n3)
        me.polygons.foreach_set("loop_start", np.concatenate([np.arange(n4) * 4, n4 * 4 + np.arange(n3) * 3]).astype(np.int32))
        me.update(calc_edges=True); me.validate()
        a = me.attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
        me.shade_smooth()
        ob = bpy.data.objects.new(name, me)
        (col or bpy.context.scene.collection).objects.link(ob)
        if mat:
            me.materials.append(mat)
        if parent:
            ob.parent = parent
        return ob


def _slope(D, i):
    out = np.zeros((len(i), 3), np.float32)
    for a in range(3):
        u, d = i.copy(), i.copy()
        u[:, a] = np.minimum(u[:, a] + 1, D.shape[a] - 1); d[:, a] = np.maximum(d[:, a] - 1, 0)
        out[:, a] = D[u[:, 0], u[:, 1], u[:, 2]] - D[d[:, 0], d[:, 1], d[:, 2]]
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)


def bend(pts, radii, fine=4):
    """Catmull-Rom through points and radii."""
    P = np.array(pts, float)
    R = np.array(radii if hasattr(radii, "__len__") else [radii] * len(P), float)
    if len(R) != len(P):
        R = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(R)), R)
    if len(P) < 3:
        return [P[0] * (1 - t) + P[-1] * t for t in np.linspace(0, 1, fine + 1)], [R[0] * (1 - t) + R[-1] * t for t in np.linspace(0, 1, fine + 1)]
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out, rad = [], []
    for i in range(1, len(Q) - 2):
        for t in np.arange(fine) / fine:
            out.append(.5 * (2 * Q[i] + (Q[i + 1] - Q[i - 1]) * t + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2]) * t * t + (3 * Q[i] - Q[i - 1] - 3 * Q[i + 1] + Q[i + 2]) * t ** 3))
            rad.append(R[i - 1] * (1 - t) + R[i] * t)
    return out + [P[-1]], rad + [R[-1]]
