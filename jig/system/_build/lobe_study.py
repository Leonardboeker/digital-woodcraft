# Lobed (cycloidal) carrier disc in a toothed seat: lift curve and turning torque. Plain Python + shapely.
# Run: python lobe_study.py. Prints the design (eccentricity 4) with the hybrid LJ2H, and, for comparison, lower
# and higher lobes.
# The disc is turned in 0.5 deg sub-steps, and at each step it is lifted until it just clears the seat; the steepest
# climb dz/dth is the lever arm of the weight. Friction: the rim slides in the seat like a plain bearing.
import math
from shapely.geometry import Polygon, box, Point
from shapely import affinity
from shapely.ops import unary_union

H = 340.0

def cycloid(R, Rr, E, N, n=2400):
    """Cycloidal disc for N pins (N-1 lobes): pin circle R, pin radius Rr, eccentricity E."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        psi = math.atan2(math.sin((1 - N) * t), R / (E * N) - math.cos((1 - N) * t))
        x = R * math.cos(t) - Rr * math.cos(t + psi) - E * math.cos(N * t)
        y = -R * math.sin(t) + Rr * math.sin(t + psi) + E * math.sin(N * t)
        pts.append((x, y))
    return pts

def disc_poly(R, Rr, E, N=25):
    pts = cycloid(R, Rr, E, N)
    rs = [math.hypot(*p) for p in pts]
    i = max(range(len(pts)), key=lambda k: rs[k])
    a_tip = math.degrees(math.atan2(pts[i][1], pts[i][0]))
    poly = Polygon(pts)
    poly = affinity.rotate(poly, -90.0 - a_tip, origin=(0, 0))      # a lobe tip at 6 o'clock
    return poly, max(rs), min(rs)

def seat_poly(disc, r_tip, beta, c=0.5, w=300.0, z0=16.0, step=20.0):
    d0 = affinity.translate(disc, 0, H)
    plate = box(-w, z0, w, H)
    wedge_pts = [(0, H)] + [(1000 * math.cos(math.radians(a)), H + 1000 * math.sin(math.radians(a)))
                            for a in [-90 - beta + k * (2 * beta) / 40 for k in range(41)]]
    wedge = Polygon(wedge_pts)
    outside = Point(0, H).buffer(r_tip + step, 256).difference(wedge)
    return plate.difference(unary_union([d0.buffer(c, 32), outside])), d0

def lift_curve(disc, seat, th_max=15.0, dth=0.5, ys=None):
    ys = ys or [k * 0.25 for k in range(-16, 17)]           # sideways shift of the disc in the seat, -4..4 mm
    out = []
    for i in range(int(th_max / dth) + 1):
        th = i * dth
        dr = affinity.rotate(disc, th, origin=(0, 0))
        best = None
        for y in ys:
            lo, hi = -2.0, 40.0
            if affinity.translate(dr, y, H + hi).intersection(seat).area > 0.01:
                continue
            for _ in range(16):
                m = (lo + hi) / 2
                if affinity.translate(dr, y, H + m).intersection(seat).area > 0.01:
                    lo = m
                else:
                    hi = m
            if best is None or hi < best[0]:
                best = (hi, y)
        out.append((th, best[0], best[1]))
    return out

DISC_PAIR_KG = 8.2     # two discs: hub 3.03 + rim ring 1.07 kg each (birch plywood 680 kg/m3, assumed)
MU = 0.25              # plywood on plywood in the seat, oiled and waxed (assumed)


def report(R, Rr, E, beta):
    disc, rt, rr = disc_poly(R, Rr, E)
    seat, d0 = seat_poly(disc, rt, beta)
    curve = lift_curve(disc, seat)
    z0 = curve[0][1]
    lifts = [(th, z - z0, y) for th, z, y in curve]
    peak = max(lifts, key=lambda t: t[1])
    slopes = [((lifts[k][0] + lifts[k + 1][0]) / 2, (lifts[k + 1][1] - lifts[k][1]) / math.radians(lifts[k + 1][0] - lifts[k][0]))
              for k in range(len(lifts) - 1)]
    th_s, slope = max(slopes, key=lambda t: t[1])                 # mm/rad: the lever arm of the weight
    first5 = [m for th, m in slopes if th <= 5.0]
    print("R %.0f Rr %.0f E %.1f seat +-%.0f deg | tip R%.1f root R%.1f | lift %.1f mm at %.1f deg | dz/dth over the "
          "first 5 deg %.0f-%.0f mm/rad, steepest at %.1f deg" % (R, Rr, E, beta, rt, rr, peak[1], peak[0], min(first5),
                                                                  max(first5), th_s))
    for kg in (25, 60, 145):
        w = (kg + DISC_PAIR_KG) * 9.81                            # N: log + two discs
        t_lift = w * slope / 1000.0                               # N m: lifting the cartridge over the teeth
        t = t_lift + MU * w * rt / 1000.0                         # + friction: mu x weight x rim radius
        f0, f1 = t_lift / rt * 1000.0, t / rt * 1000.0            # N at the rim
        print("   log %3d kg: torque %.0f N m, with friction %.0f N m | at the rim: one person %.0f-%.0f N, two "
              "people %.0f-%.0f N each" % (kg, t_lift, t, f0, f1, f0 / 2, f1 / 2))
    print("   holds an off-centre log up to %.0f mm (friction not counted); back at 15 deg the lift is %.2f mm (should "
          "be 0)" % (slope, lifts[-1][1]))
    return slope, rt


def hybrid(slope, rt, r_v=125.0, mu_v=0.4):
    """LJ2H, strap loose: half the log and disc A sit on the seat and are lifted at each step; the other half lies
    in LJ1's V, whose 45 deg flanks carry 1.41 x that load (bark on plywood, mu_v assumed); r_v = log radius there."""
    for kg in (25, 60):
        wa, wv = (kg / 2 + DISC_PAIR_KG / 2) * 9.81, kg / 2 * 9.81
        t = wa * slope / 1000.0 + MU * wa * rt / 1000.0 + mu_v * wv * math.sqrt(2.0) * r_v / 1000.0
        print("   hybrid LJ2H, log %d kg: torque %.0f N m, %.0f N at the rim" % (kg, t, t / rt * 1000.0))


if __name__ == "__main__":
    slope, rt = report(289.0, 14.0, 4.0, 30.0)   # the design: 25-pin cycloid, eccentricity 4, seat over +-30 deg
    hybrid(slope, rt)
    for e in (3.0, 5.0, 6.0):               # lower and higher lobes, for comparison
        report(289.0, 14.0, e, 30.0)
