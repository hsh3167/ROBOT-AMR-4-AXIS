"""두 버전 역기구학 (mm, deg). 시뮬레이션 JS 와 같은 식."""
import math
from params import FIVEBAR as F, SERIAL as S


def fivebar_ik(x, y, d=None, L1=None, L2=None):
    """5절: 팔꿈치 바깥쪽 모드. 손목 보상 q4 = yaw - phiL"""
    d = d or F['d']; L1 = L1 or F['L1']; L2 = L2 or F['L2']
    out = {}
    for key, bx, sgn in (('A', -d / 2, 1), ('B', d / 2, -1)):
        vx, vy = x - bx, y; r = math.hypot(vx, vy)
        c = (r * r + L1 * L1 - L2 * L2) / (2 * L1 * r)
        if abs(c) > 1: raise ValueError('도달 불가')
        q = math.atan2(vy, vx) + sgn * math.acos(c)
        out['q' + key] = math.degrees(q); out['E' + key] = (bx + L1 * math.cos(q), L1 * math.sin(q))
    out['phiL'] = math.degrees(math.atan2(y - out['EA'][1], x - out['EA'][0]))
    out['phiR'] = math.degrees(math.atan2(y - out['EB'][1], x - out['EB'][0]))
    return out


def serial_ik(x, y, L1=None, L2=None, elbow=-1):
    """직렬: elbow=-1 (q2<0) 가지. 손목 보상 q4 = yaw - (q1+q2)"""
    L1 = L1 or S['L1']; L2 = L2 or S['L2']
    c2 = (x * x + y * y - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    if abs(c2) > 1: raise ValueError('도달 불가')
    q2 = elbow * math.acos(c2)
    q1 = math.atan2(y, x) - math.atan2(L2 * math.sin(q2), L1 + L2 * math.cos(q2))
    return {'q1': math.degrees(q1), 'q2': math.degrees(q2), 'E': (L1 * math.cos(q1), L1 * math.sin(q1))}


if __name__ == '__main__':
    print(fivebar_ik(0, 170)); print(serial_ik(0, 190))
