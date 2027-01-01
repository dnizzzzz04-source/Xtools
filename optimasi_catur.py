#!/usr/bin/env python3
"""Uji dan optimasi Catur XTools: aturan, AI (lama vs baru), dan matchmaking.

python optimasi_catur.py [perft|bench|duel|match|all] [jumlah_game_duel] [mulai_dari]
"""
import random
import sys
import time

K = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
S = [(-1, 0), (1, 0), (0, -1), (0, 1)]
D = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
A = S + D
VAL = [0, 100, 320, 330, 500, 900, 0]
INF = 1_000_000

# ---------- aturan (sama dengan Chess.kt). Posisi = (papan, putih, rokade, en_passant) ----------
def at(b, r, c):
    return b[r * 8 + c] if 0 <= r < 8 and 0 <= c < 8 else 99

def attacked(b, s, white):
    r, c = divmod(s, 8)
    k = 1 if white else -1
    row = r + 1 if white else r - 1
    if at(b, row, c - 1) == k or at(b, row, c + 1) == k:
        return True
    if any(at(b, r + a, c + d) == 2 * k for a, d in K) or any(at(b, r + a, c + d) == 6 * k for a, d in A):
        return True
    for dirs, piece in ((S, 4), (D, 3)):
        for a, d in dirs:
            y, x = r + a, c + d
            while at(b, y, x) == 0:
                y, x = y + a, x + d
            if at(b, y, x) in (piece * k, 5 * k):
                return True
    return False

def in_check(p, white):
    return attacked(p[0], p[0].index(6 if white else -6), not white)

def pseudo(p):
    b, w, castle, ep = p
    k = 1 if w else -1
    out = []
    for s in range(64):
        t = b[s] * k
        if t <= 0:
            continue
        r, c = divmod(s, 8)

        def free(y, x):
            v = at(b, y, x)
            return v != 99 and v * k <= 0

        def add(y, x, promo=0):
            out.append((s, y * 8 + x, promo))

        def slide(dirs):
            for a, d in dirs:
                y, x = r + a, c + d
                while free(y, x):
                    add(y, x)
                    if at(b, y, x) != 0:
                        break
                    y, x = y + a, x + d

        if t == 1:
            y = r - k

            def pawn(x):
                if y in (0, 7):
                    for promo in (2, 3, 4, 5):
                        add(y, x, promo)
                else:
                    add(y, x)
            if at(b, y, c) == 0:
                pawn(c)
                if r == (6 if w else 1) and at(b, r - 2 * k, c) == 0:
                    add(r - 2 * k, c)
            for x in (c - 1, c + 1):
                if 0 <= x < 8 and (at(b, y, x) * k < 0 or y * 8 + x == ep):
                    pawn(x)
        elif t == 3:
            slide(D)
        elif t == 4:
            slide(S)
        elif t == 5:
            slide(A)
        else:
            for a, d in (K if t == 2 else A):
                if free(r + a, c + d):
                    add(r + a, c + d)
            if t == 6 and s == (60 if w else 4):
                bits = castle if w else castle >> 2
                if bits & 3 and not attacked(b, s, not w):
                    if bits & 1 and b[s + 1] == b[s + 2] == 0 and b[s + 3] == 4 * k and not attacked(b, s + 1, not w):
                        add(r, c + 2)
                    if bits & 2 and b[s - 1] == b[s - 2] == b[s - 3] == 0 and b[s - 4] == 4 * k and not attacked(b, s - 1, not w):
                        add(r, c - 2)
    return out

def make(p, m):
    b, w, castle, ep = p
    f, t, promo = m
    n = list(b)
    piece = n[f]
    pawn = abs(piece) == 1
    if pawn and t == ep:
        n[t + (8 if w else -8)] = 0
    n[t] = piece if not promo else (promo if w else -promo)
    n[f] = 0
    if abs(piece) == 6 and abs(t - f) == 2:
        rook = t + 1 if t > f else t - 2
        n[t - 1 if t > f else t + 1], n[rook] = n[rook], 0
    for s in (f, t):
        castle &= {60: 12, 63: 14, 56: 13, 4: 3, 7: 11, 0: 7}.get(s, 15)
    return (n, not w, castle, (f + t) // 2 if pawn and abs(t - f) == 16 else -1)

def legal(p):
    return [m for m in pseudo(p) if not in_check(make(p, m), p[1])]

def fen(text):
    rows, side, castle, ep = text.split()[:4]
    b = []
    for ch in rows.replace("/", ""):
        b += [0] * int(ch) if ch.isdigit() else [("pnbrqk".index(ch.lower()) + 1) * (1 if ch.isupper() else -1)]
    rights = sum(v for k, v in zip("KQkq", (1, 2, 4, 8)) if k in castle)
    square = -1 if ep == "-" else (8 - int(ep[1])) * 8 + ord(ep[0]) - 97
    return (b, side == "w", rights, square)

START = fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -")
KIWI = fen("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -")
ENDGAME = fen("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - -")
MIDDLE = fen("r1bq1rk1/pp2bppp/2n1pn2/3p4/2PP4/2N1PN2/PP2BPPP/R1BQ1RK1 w - -")

def perft(p, depth):
    return 1 if depth == 0 else sum(perft(make(p, m), depth - 1) for m in legal(p))

# ---------- AI ----------
def score(p):
    total = 0
    for s, piece in enumerate(p[0]):
        if not piece:
            continue
        t, r = abs(piece), s // 8
        center = 7 - (abs(2 * r - 7) + abs(2 * (s % 8) - 7)) // 2
        if t == 1:
            bonus = (6 - r if piece > 0 else r - 1) * 6 + center * 3
        elif t in (2, 3):
            bonus = center * 8
        elif t == 6:
            bonus = 25 if r in (0, 7) else 0
        else:
            bonus = center * 2
        total += VAL[t] + bonus if piece > 0 else -(VAL[t] + bonus)
    return total if p[1] else -total

class Timeout(Exception):
    pass

class Engine:
    """new=False meniru AI lama; new=True: urutan langkah lebih pintar, tabel transposisi, killer move."""

    def __init__(self, new, seconds=None):
        self.new, self.nodes, self.table, self.killers = new, 0, {}, {}
        self.deadline = time.time() + seconds if seconds else None

    def tick(self):
        self.nodes += 1
        if self.deadline and self.nodes & 255 == 0 and time.time() > self.deadline:
            raise Timeout

    def ordered(self, p, moves, first=None, ply=0):
        b = p[0]
        if not self.new:
            return sorted(moves, key=lambda m: -VAL[abs(b[m[1]])])

        def priority(m):
            if m == first:
                return 1_000_000
            victim = abs(b[m[1]])
            if victim:
                return 100_000 + VAL[victim] * 10 - VAL[abs(b[m[0]])]
            if m[2]:
                return 90_000 + m[2]
            return 80_000 if m in self.killers.get(ply, ()) else 0
        return sorted(moves, key=priority, reverse=True)

    def children(self, p, moves):
        # AI lama menyaring semua langkah legal dulu; AI baru hanya saat langkahnya dicoba
        for m in moves:
            child = make(p, m)
            if not self.new or not in_check(child, p[1]):
                yield m, child

    def moves(self, p):
        return pseudo(p) if self.new else legal(p)

    def quiet(self, p, alpha, beta, depth):
        self.tick()
        stand = score(p)
        if stand >= beta or depth == 0:
            return stand
        alpha = max(alpha, stand)
        captures = [m for m in self.moves(p) if p[0][m[1]]]
        for _, child in self.children(p, self.ordered(p, captures)):
            v = -self.quiet(child, -beta, -alpha, depth - 1)
            if v >= beta:
                return v
            alpha = max(alpha, v)
        return alpha

    def search(self, p, depth, alpha, beta, ply):
        if depth == 0:
            return self.quiet(p, alpha, beta, 6 if self.new else 4)
        self.tick()
        key = entry = None
        if self.new:
            key = (tuple(p[0]), p[1], p[2], p[3])
            entry = self.table.get(key)
            if entry and entry[0] >= depth:
                _, value, flag, _ = entry
                if flag == 0 or (flag == 1 and value >= beta) or (flag == 2 and value <= alpha):
                    return value
        start, best, best_move, any_legal = alpha, -INF, None, False
        for m, child in self.children(p, self.ordered(p, self.moves(p), entry and entry[3], ply)):
            any_legal = True
            v = -self.search(child, depth - 1, -beta, -alpha, ply + 1)
            if v > best:
                best, best_move = v, m
            alpha = max(alpha, v)
            if alpha >= beta:
                if self.new and not p[0][m[1]]:
                    self.killers[ply] = (m,) + self.killers.get(ply, ())[:1]
                break
        if not any_legal:
            return -100_000 + ply if in_check(p, p[1]) else 0
        if self.new:
            flag = 2 if best <= start else 1 if best >= beta else 0
            self.table[key] = (depth if abs(best) < 90_000 else 0, best, flag, best_move)
        return best

    def root(self, p, depth, first):
        best, top, alpha = first, -INF, -INF
        for m in self.ordered(p, legal(p), first):
            v = -self.search(make(p, m), depth - 1, -INF, -alpha, 1)
            if v > top:
                best, top = m, v
            alpha = max(alpha, v)
        return best

    def think(self, p, max_depth=8):
        best = legal(p)[0]
        self.reached = 0
        try:
            for depth in range(1, max_depth + 1):
                best = self.root(p, depth, best)
                self.reached = depth
        except Timeout:
            pass
        return best

def bench():
    print("\nKecepatan AI (kedalaman 3, posisi yang sama)")
    totals = {False: [0, 0.0], True: [0, 0.0]}
    for name, p in (("awal", START), ("tengah", MIDDLE), ("rumit", KIWI), ("akhir", ENDGAME)):
        for new in (False, True):
            engine, t = Engine(new), time.time()
            engine.think(p, 3)
            dt = time.time() - t
            totals[new][0] += engine.nodes
            totals[new][1] += dt
            print(f"  {name:7} {'baru' if new else 'lama'}: {engine.nodes:7} node {dt:6.2f} dtk")
    print(f"  total: {totals[False][1] / totals[True][1]:.1f}x lebih cepat")

def duel(games, first=0, seconds=0.4):
    print(f"\nDuel AI lama vs baru, waktu pikir sama ({seconds} dtk per langkah)")
    wins = draws = losses = 0
    for g in range(first, first + games):
        rng = random.Random(g // 2)  # pembukaan sama dimainkan dua warna
        p = START
        for _ in range(4):
            p = make(p, rng.choice(legal(p)))
        new_white = g % 2 == 0
        seen, result = {}, None
        for _ in range(110):
            if not legal(p):
                result = 0 if not in_check(p, p[1]) else (-1 if p[1] else 1)
                break
            key = (tuple(p[0]), p[1])
            seen[key] = seen.get(key, 0) + 1
            if seen[key] >= 3:
                result = 0
                break
            p = make(p, Engine(p[1] == new_white, seconds).think(p))
        if result is None:  # terlalu panjang: nilai dari materi
            material = sum(VAL[abs(v)] * (1 if v > 0 else -1) for v in p[0])
            result = 1 if material >= 200 else -1 if material <= -200 else 0
        mine = result if new_white else -result
        wins, draws, losses = wins + (mine > 0), draws + (mine == 0), losses + (mine < 0)
        print(f"  game {g + 1}: AI baru {'menang' if mine > 0 else 'kalah' if mine < 0 else 'remis'}", flush=True)
    print(f"  AI baru: {wins} menang, {draws} remis, {losses} kalah")

# ---------- simulasi matchmaking ----------
def player(uid, db, safe):
    """Satu pemain. Setiap yield = satu permintaan ke Firebase (transaksi dianggap atomik)."""
    mine = uid
    yield
    db["games"][mine] = {"status": "waiting", "w": uid}
    while True:
        yield
        if db["games"].get(mine, {}).get("status") == "playing":
            return mine, "w"
        yield
        queue, target = db["queue"], None
        if queue and queue[0] != uid:
            target, db["queue"] = queue[1], None
        else:
            db["queue"] = (uid, mine)
        if not target:
            continue
        if safe:  # perbaikan: tutup game sendiri dulu, kecuali sudah ada yang masuk
            yield
            if db["games"].get(mine, {}).get("status") == "playing":
                return mine, "w"
            db["games"].pop(mine, None)
        yield
        game = db["games"].get(target)
        joined = bool(game) and game["status"] == "waiting"
        if joined:
            game.update(status="playing", b=uid)
        if joined:
            if not safe:
                yield
                db["games"].pop(mine, None)
            return target, "b"
        if safe:
            yield
            db["games"][mine] = {"status": "waiting", "w": uid}

def match(trials=3000):
    print(f"\nSimulasi matchmaking ({trials} percobaan, 6 pemain menekan cari bersamaan)")
    for safe in (False, True):
        stranded = matched = broken_trials = 0
        for trial in range(trials):
            rng = random.Random(trial)
            db = {"queue": None, "games": {}}
            running = {f"p{i}": player(f"p{i}", db, safe) for i in range(6)}
            results = {}
            for _ in range(600):
                if not running:
                    break
                uid = rng.choice(list(running))
                try:
                    next(running[uid])
                except StopIteration as done:
                    results[uid] = done.value
                    del running[uid]
            bad = 0
            for uid, (gid, side) in results.items():
                game = db["games"].get(gid)
                ok = game and game["status"] == "playing" and game.get(side) == uid
                bad += not ok
                matched += bool(ok)
            stranded += bad
            broken_trials += bad > 0
        print(f"  {'baru' if safe else 'lama'}: {matched} pemain dapat lawan, {stranded} nyangkut "
              f"di game yang sudah terhapus ({broken_trials} percobaan bermasalah)")

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("perft", "all"):
        for name, p, d, expected in (("awal", START, 4, 197281), ("rumit", KIWI, 3, 97862), ("akhir", ENDGAME, 4, 43238)):
            got = perft(p, d)
            print(f"perft {name}: {got} {'OK' if got == expected else 'SALAH, seharusnya ' + str(expected)}")
    if what in ("bench", "all"):
        bench()
    if what in ("match", "all"):
        match()
    if what in ("duel", "all"):
        duel(int(sys.argv[2]) if len(sys.argv) > 2 else 4, int(sys.argv[3]) if len(sys.argv) > 3 else 0)
