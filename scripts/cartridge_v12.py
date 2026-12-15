"""OptoSens through-tube cartridge (v12), parametric by slit height. Same geometry as the Orca CAD v11 bodies.
Needs cadquery-ocp (OCP). usage: cartridge_v12.py [outdir=build] [slit=0.2]
 -> <outdir>/cartridge_v12_slit<slit>.step (case coordinates) and ..._standing.stl (print orientation).
The working part is slit 0.2 (two notches). Notches = slit height in tenths."""
import math, pathlib, struct, sys
from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax1, gp_Ax2, gp_Trsf
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Transform
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.TopLoc import TopLoc_Location
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs

K = (15.003125 - 7.95) / (141.45 - 73.425)          # filament line, case coordinates
AXIS, BEAM, SLIT_C = 7.95, 141.45, 7.95 + 0.4
HOLE, BODY_HALF, BORE_HALF = 4.4, 2.47, 2.04         # fork zone: flat bore sides -> wall 0.43
Y0, Y1, FLOOR = 134.45, 151.7, 3.2
axis = lambda y: AXIS - K * (y - BEAM)

def box(x0, x1, y0, y1, z0, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()
def tilt(s):                                          # horizontal tool -> onto the filament line
    t = gp_Trsf(); t.SetRotation(gp_Ax1(gp_Pnt(0, BEAM, AXIS), gp_Dir(1, 0, 0)), -math.atan(K))
    return BRepBuilderAPI_Transform(s, t, True).Shape()
def body(half, y0, y1):                               # flat bottom, top parallel to the bore
    p = BRepBuilderAPI_MakePolygon()
    for y, z in ((y0, FLOOR), (y1, FLOOR), (y1, axis(y1) + 2.75), (y0, axis(y0) + 2.75)):
        p.Add(gp_Pnt(-half, y, z))
    p.Close()
    return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(p.Wire()).Face(), gp_Vec(2 * half, 0, 0)).Shape()
fuse = lambda a, b: BRepAlgoAPI_Fuse(a, b).Shape()
cut = lambda a, b: BRepAlgoAPI_Cut(a, b).Shape()

def cartridge(slit, notches, side):
    s = body(2.4, Y0, Y1)
    for half, a, b in ((BODY_HALF, 138.0, 144.9), (3.2, Y0, 138.2), (3.2, 144.75, Y1)):
        s = fuse(s, body(half, a, b))
    bore = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, 133.9, AXIS), gp_Dir(0, 1, 0)), HOLE / 2, 152.3 - 133.9)
    s = cut(s, tilt(bore.Shape()))
    for a, b in ((-BODY_HALF, -BORE_HALF), (BORE_HALF, BODY_HALF)):
        s = fuse(s, tilt(box(a, b, 138.2, 144.75, AXIS - 1.0, AXIS + 1.0)))
    s = cut(s, tilt(box(-3.5, 3.5, BEAM - 3, BEAM + 3, SLIT_C - slit / 2, SLIT_C + slit / 2)))
    for j in range(notches):
        x, y = side * 3.2, 145.6 + 1.2 * j
        s = cut(s, box(x - 0.5, x + 0.5, y - 0.25, y + 0.25, 3.0, 12.0))
    assert BRepCheck_Analyzer(s).IsValid()
    e, n = TopExp_Explorer(s, TopAbs_SOLID), 0
    while e.More(): n += 1; e.Next()
    assert n == 1, n
    return s

FACE = getattr(TopoDS, "Face_s", None) or TopoDS.Face       # OCP 7.x / 8.x

def volume(s):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); return g.Mass()

def mesh(s, dx):
    BRepMesh_IncrementalMesh(s, 0.01, False, 0.1, True)
    ix, V, T = {}, [], []
    e = TopExp_Explorer(s, TopAbs_FACE)
    while e.More():
        f = FACE(e.Current()); loc = TopLoc_Location(); tri = BRep_Tool.Triangulation_s(f, loc); e.Next()
        m = []
        for i in range(1, tri.NbNodes() + 1):
            q = tri.Node(i).Transformed(loc.Transformation())
            k = (round(q.X() + dx, 3), round(q.Y() - Y0, 3), round(q.Z() - FLOOR, 3))
            if k not in ix: ix[k] = len(V); V.append(k)
            m.append(ix[k])
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(i).Get()
            if f.Orientation() == TopAbs_REVERSED: b, c = c, b
            t = (m[a-1], m[b-1], m[c-1])
            if len(set(t)) == 3: T.append(t)
    ed = {}
    for a, b, c in T:
        for u in ((a, b), (b, c), (c, a)): ed[u] = ed.get(u, 0) + 1
    assert all(ed.get((v, u), 0) == k for (u, v), k in ed.items()), "open mesh"
    return V, T

# the generator must reproduce the piece that worked on the bench (Orca CAD cart_slit_0.4: 472.5 mm3)
ref = volume(cartridge(0.4, 1, 1))
assert abs(ref - 472.5) < 0.3, ref
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "build"); out.mkdir(parents=True, exist_ok=True)
slit = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
s = cartridge(slit, round(slit * 10), -1)
w = STEPControl_Writer(); w.Transfer(s, STEPControl_AsIs); w.Write(str(out / f"cartridge_v12_slit{slit}.step"))
V, T = mesh(s, 0.0)
zc = max(v[2] for v in V) / 2
P = [(x, -(z - zc), y) for x, y, z in V]             # stand it up: tall rear end (y = Y0) on the plate
with open(out / f"cartridge_v12_slit{slit}_standing.stl", "wb") as f:
    f.write(b"OptoSens cartridge v12".ljust(80)); f.write(struct.pack("<I", len(T)))
    for a, b, c in T:
        f.write(struct.pack("<12fH", 0, 0, 0, *P[a], *P[b], *P[c], 0))
print(f"slit {slit}: {volume(s):.2f} mm3, {len(T)} triangles, watertight")
