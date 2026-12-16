import random
import sys


def run(jitter, clients=1000, capacity=150, base=1.0, max_attempts=8, seed=7):
    """Server answers at most `capacity` requests per second; the others fail and retry."""
    rnd = random.Random(seed)
    pending = [(0.0, 0)] * clients
    peak = failed = served = last = 0
    sec = 0
    while pending and sec < 400:
        now = [p for p in pending if int(p[0]) == sec]
        later = [p for p in pending if int(p[0]) != sec]
        peak = max(peak, len(now))
        rnd.shuffle(now)
        ok, ko = now[:capacity], now[capacity:]
        served += len(ok)
        failed += len(ko)
        last = sec if ok else last
        nxt = []
        for t, a in ko:
            if a + 1 < max_attempts:
                d = base * 2 ** a
                nxt.append((sec + 1 + (rnd.uniform(0, d) if jitter else d), a + 1))
        pending = later + nxt
        sec += 1
    return {'pic': peak, 'echecs': failed, 'servis': served, 'secondes': last}


if __name__ == '__main__':
    print('sans alea :', run(False))
    print('avec alea :', run(True))
