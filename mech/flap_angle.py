import sys, importlib
sys.path.insert(0, r"C:\Users\myl\Claude_Work\projects\eink-thermo-clock\mech")
mod = sys.argv[1] if len(sys.argv) > 1 else "gen_case"
G = importlib.import_module(mod)
bc = G.back_cover().val(); fs = G.front_shell().val(); fl = G.flap().val()
def hit(th):
    f = fl.rotate((0, G.FL_AX, G.AX_Z), (1, G.FL_AX, G.AX_Z), th)
    vb = bc.intersect(f).Volume(); vf = fs.intersect(f).Volume()
    return vb, vf
print("closed", hit(0))
lim = None
for th in range(2, 60, 2):
    vb, vf = hit(th)
    if vb > 0.05 or vf > 0.05:
        lim = th; print("first contact at", th, vb, vf); break
if lim:
    for t10 in range((lim - 2) * 10, lim * 10 + 1, 5):
        vb, vf = hit(t10 / 10)
        if vb > 0.05 or vf > 0.05: print("limit ~", t10 / 10, "deg", round(vb, 2), round(vf, 2)); break
