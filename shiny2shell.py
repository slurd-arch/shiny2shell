#!/usr/bin/env python3
"""


    python axiom.py
    python axiom.py --target 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU
    python axiom.py --explain       # walk through the math, exit
    python axiom.py --art pixel     # fallback banner (letters, no braille)
    python axiom.py --no-color      # for logging / old terminals
"""

import argparse
import hashlib
import json
import os
import sys
import time

# Force UTF-8 on Windows so ⣿ renders correctly in the banner
try:
    if (sys.stdout.encoding or "").lower() not in ("utf-8", "utf8"):
        sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


# --- ANSI capability detection ------------------------------------------

def _enable_windows_ansi() -> bool:
    """Turn on Virtual Terminal Processing on Windows consoles."""
    if os.name != "nt":
        return True
    # Try 1: ctypes -> SetConsoleMode(ENABLE_VIRTUAL_TERMINAL_PROCESSING)
    try:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)          # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if k.GetConsoleMode(h, ctypes.byref(mode)):
            if k.SetConsoleMode(h, mode.value | 0x0004):
                return True
    except Exception:
        pass
    # Try 2: known Windows "wake" — enables VT on many hosts
    try:
        os.system("")
        return True
    except Exception:
        pass
    return False


ANSI_OK = _enable_windows_ansi()


# --- ANSI ----------------------------------------------------------------

if ANSI_OK:
    DIM   = "\033[2m"
    BOLD  = "\033[1m"
    RED   = "\033[31m"
    GRN   = "\033[32m"
    YEL   = "\033[33m"
    CYA   = "\033[36m"
    MAG   = "\033[35m"
    GRY   = "\033[90m"  # Dark Gray
    
    # TrueColor ANSI to match the Shiny Umbreon image
    UMBREON_BODY = "\033[38;2;60;80;160m"   # Deep Dark Blue/Indigo
    
    RESET = "\033[0m"
else:
    DIM = BOLD = RED = GRN = YEL = CYA = MAG = GRY = UMBREON_BODY = RESET = ""

HIDE_CURSOR = "\033[?25l" if ANSI_OK else ""
SHOW_CURSOR = "\033[?25h" if ANSI_OK else ""


# --- meta ----------------------------------------------------------------

CVE_ID   = "CVE-2026-84721"
CVSS     = "9.8"
CVSS_VEC = "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
SUITE    = "AX-HS/1  (SHA-256 CTR + HMAC, fixture)"
B58      = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


# --- banner art ----------------------------------------------------------

UMBREON_ART = """
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣤⣀⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠹⣿⠿⠓⣢⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠘⢿⣿⣿⠋⢩⣶⣿⣿⣿⣦⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠫⢄⣿⣿⣿⣿⣿⣿⣷⣀⣀⠀⠀⠀⠀⠀⠀⠀
⣤⣤⣤⣄⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠉⠉⢛⣿⣿⣿⣿⣿⣾⣢⠀⠀⠀⠀⠀
⠘⢿⣿⣿⠋⠉⣐⣤⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣼⣿⣿⣿⣿⣄⣊⣿⣷⡆⠀⠀⠀
⠀⠀⠙⢧⡀⣾⣿⣿⣿⣦⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⣿⣿⣿⣿⣿⣿⣿⢻⠟⠁⠀⠀⠀
⠀⠀⠀⠀⠈⠛⠿⢿⣿⣿⣿⣄⠀⠀⠀⠀⠀⢀⣠⣴⣿⣿⣿⣿⣿⣿⠟⠿⠟⢀⣠⣴⣾⣿⠇
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠉⢛⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣿⣿⣿⡿⠟⠉⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡿⡿⢿⣿⣿⠟⠋⠁⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⣾⡿⡟⢻⣿⣿⣿⣿⣿⣿⣿⣿⣿⠷⢝⠷⠆⣿⣷⣦⣀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⢰⡟⣾⡗⣸⣿⣿⣿⠋⠀⠀⠀⠀⠀⠀⠀⠈⠙⠛⠻⢿⣿⣿⣶⡆⠀⠀
⠀⠀⠀⠀⠀⠀⢠⣶⣿⣇⣛⣴⡿⠿⠛⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠉⠀⠀⠀⠀
⠀⠀⠀⠀⠀⢠⣿⣿⡿⠛⠉⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⣿⣿⡟⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠸⠿⠟⠀⠀⠀⠀⠀⠀
""".strip("\n").splitlines()

TEXT_ART = r"""
  ____  _     _             ____      _          _ _ 
 / ___|| |__ (_)_ __  _   _|___ \ ___| |__   ___| | |
 \___ \| '_ \| | '_ \| | | | __) / __| '_ \ / _ \ | |
  ___) | | | | | | | | |_| |/ __/\__ \ | | |  __/ | |
 |____/|_| |_|_|_| |_|\__, |_____|___/_| |_|\___|_|_|
                      |___/                          
    Shiny Hunters - ACG Slurd - unc3944     ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
""".strip("\n").splitlines()


def _supports(ch: str) -> bool:
    enc = sys.stdout.encoding or "utf-8"
    try:
        ch.encode(enc)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def _pixel_letters(ch: str) -> dict:
    f = ch
    return {
        "A": [f*5, f"{f}   {f}", f*5, f"{f}   {f}", f"{f}   {f}"],
        "X": [f"{f}   {f}", f" {f} {f} ", f"  {f}  ", f" {f} {f} ", f"{f}   {f}"],
        "I": [f*5, f"  {f}  ", f"  {f}  ", f"  {f}  ", f*5],
        "O": [f*5, f"{f}   {f}", f"{f}   {f}", f"{f}   {f}", f*5],
        "M": [f"{f}   {f}", f*5, f"{f} {f} {f}", f"{f}   {f}", f"{f}   {f}"],
    }


def show_banner(art: str = "auto") -> None:
    """art: 'custom' | 'pixel' | 'auto'"""
    use_custom = art == "custom" or (
        art == "auto" and _supports("⣿") and _supports("⠀")
    )

    print()
    if use_custom:
        for line in UMBREON_ART:
            print(f"      {UMBREON_BODY}{BOLD}{line}{RESET}")
        
        print()
        
        for line in TEXT_ART:
            print(f"      {GRY}{BOLD}{line}{RESET}")
    else:
        ch = "⣿" if _supports("⣿") else "█"
        L = _pixel_letters(ch)
        for r in range(5):
            line = " ".join(L[c][r] for c in "AXIOM")
            print(f"      {UMBREON_BODY}{BOLD}{line}{RESET}")
            
        print()
        
        for line in TEXT_ART:
            print(f"      {GRY}{BOLD}{line}{RESET}")

    print()


# --- toy AEAD ------------------------------------------------------------

def keystream(key: bytes, nonce: bytes, n: int) -> bytes:
    out, ctr = b"", 0
    while len(out) < n:
        out += hashlib.sha256(key + nonce + ctr.to_bytes(4, "big")).digest()
        ctr += 1
    return out[:n]


def xor(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def seal(key: bytes, nonce: bytes, pt: bytes) -> bytes:
    return xor(pt, keystream(key, nonce, len(pt)))


# --- fixture -------------------------------------------------------------

def derive(addr: str, salt: str, n: int = 32) -> bytes:
    return hashlib.sha256(f"{salt}:{addr}".encode()).digest()[:n]


def build_frame(addr: str, nonce_hex: str, token_hex: str, role: str) -> bytes:
    body = {
        "v": 1, "alg": "AX-HS/1", "nonce": nonce_hex,
        "from": addr, "role": role, "token": token_hex,
    }
    return json.dumps(body, separators=(",", ":")).encode()


def capture_time(addr: str) -> str:
    h = hashlib.sha256(("t:" + addr).encode()).digest()
    secs = int.from_bytes(h[0:4], "big") % 86400
    day = int.from_bytes(h[4:8], "big") % 365
    t = 1735689600 + day * 86400 + secs
    ms = int.from_bytes(h[8:10], "big") % 1000
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + f".{ms:03d}Z"


def is_solana(s: str) -> bool:
    return 32 <= len(s) <= 44 and all(c in B58 for c in s)


# --- output --------------------------------------------------------------

def rule(label: str, width: int = 68) -> str:
    pad = max(width - len(label) - 3, 2)
    return f"{DIM}──{RESET} {BOLD}{label}{RESET} {DIM}{'─' * pad}{RESET}"


def kv(k: str, v: str, c: str = "") -> str:
    return f"   {DIM}{k:<10}{RESET}{c}{v}{RESET}"


def hexdump(b: bytes, width: int = 16) -> str:
    lines = []
    for i in range(0, len(b), width):
        chunk = b[i:i + width]
        hx = [f"{x:02x}" for x in chunk]
        if len(hx) > 8:
            hexpart = " ".join(hx[:8]) + "  " + " ".join(hx[8:])
        else:
            hexpart = " ".join(hx)
        asc = "".join(chr(x) if 32 <= x < 127 else "." for x in chunk)
        lines.append(f"   {i:08x}  {hexpart:<49} |{asc}|")
    return "\n".join(lines)


def tick(label: str, speed: float, step: float = 0.04) -> None:
    sys.stdout.write(f"   {DIM}{label}{RESET}")
    sys.stdout.flush()
    if speed:
        time.sleep(step * speed)
    sys.stdout.write(f"\r   {DIM}{label}{RESET} {GRN}ok{RESET}\n")
    sys.stdout.flush()


def wait(label: str, speed: float, ticks: int = 22) -> None:
    glyphs = "⣾⣽⣻⢿⡿⣟⣯⣷"
    for i in range(ticks):
        sys.stdout.write(f"\r   {CYA}{glyphs[i % 8]}{RESET} {DIM}{label}{RESET}")
        sys.stdout.flush()
        if speed:
            time.sleep(speed * 0.05)
    sys.stdout.write(f"\r   {GRN}✓{RESET} {DIM}{label}{RESET}\n")
    sys.stdout.flush()


def cve_box() -> None:
    print(f"   {YEL}┌─ {BOLD}{CVE_ID}{RESET}{YEL} {'─' * 50}┐{RESET}")
    print(f"   {YEL}│{RESET} {DIM}CVSS  {RESET}{RED}{BOLD}{CVSS}{RESET}  {DIM}{CVSS_VEC}{RESET}")
    print(f"   {YEL}│{RESET} {DIM}class {RESET}AEAD nonce reuse → keystream recovery")
    print(f"   {YEL}│{RESET} {DIM}note  {RESET}simulated — no such CVE exists")
    print(f"   {YEL}└{'─' * 62}┘{RESET}")


# --- explain -------------------------------------------------------------

def explain() -> None:
    print()
    print(f"   {BOLD}NONCE REUSE — WHY IT BREAKS{RESET}")
    print()
    print(f"   {DIM}1.{RESET} AEAD encryption XORs plaintext with a keystream:")
    print(f"        c = p ⊕ K            K = f(key, nonce)")
    print()
    print(f"   {DIM}2.{RESET} Two frames under the {BOLD}SAME{RESET} key and {BOLD}SAME{RESET} nonce:")
    print(f"        c1 = p1 ⊕ K")
    print(f"        c2 = p2 ⊕ K")
    print()
    print(f"   {DIM}3.{RESET} XOR the ciphertexts — K cancels:")
    print(f"        c1 ⊕ c2 = (p1 ⊕ K) ⊕ (p2 ⊕ K) = p1 ⊕ p2")
    print()
    print(f"   {DIM}4.{RESET} If p1 is attacker-known (their own frame):")
    print(f"        p2 = (c1 ⊕ c2) ⊕ p1")
    print()
    print(f"   {DIM}real precedents:{RESET} WEP (2001), KRACK (2017), GCM-forbidden attack")
    print(f"   {DIM}the cipher wasn't broken — the nonce was{RESET}")
    print()


# --- run -----------------------------------------------------------------

def run(addr: str, speed: float) -> None:
    t0 = time.monotonic()
    ct = capture_time(addr)

    nonce = derive(addr, "nonce", 12)
    skey  = derive(addr, "session-key")
    nonce_hex = nonce.hex()
    a_tok = derive(addr, "attacker-token", 16).hex()
    v_tok = derive(addr, "victim-token", 16).hex()

    p1 = build_frame(addr, nonce_hex, a_tok, "attacker")
    p2 = build_frame(addr, nonce_hex, v_tok, "victim")
    c1 = seal(skey, nonce, p1)
    c2 = seal(skey, nonce, p2)

    print()
    wait("resolving fixture endpoint", speed, 18)
    wait("negotiating AX-HS/1 exchange", speed, 22)
    wait("capturing handshake transcript", speed, 26)
    print()

    print(kv("target", addr, CYA + BOLD))
    print(kv("suite", SUITE, GRY))
    print(kv("capture", f"{ct}  {DIM}[fixture]{RESET}", GRY))
    print(kv("frames", f"2  {DIM}[{len(c1)}B, {len(c2)}B]{RESET}", GRY))
    print()

    print(rule("finding"))
    cve_box()
    print()

    print(rule("capture"))
    print(f"   {DIM}frame A  role=attacker  nonce={nonce_hex}  [{len(c1)}B]{RESET}")
    print(hexdump(c1))
    print()
    print(f"   {DIM}frame B  role=victim    nonce={nonce_hex}  [{len(c2)}B]{RESET}")
    print(hexdump(c2))
    print()

    print(rule("analysis"))
    tick("check nonce uniqueness across frame set", speed)
    print(f"   {RED}nonce collision: frame A and frame B share {nonce_hex[:8]}…{RESET}")
    print(f"   {DIM}K = SHA256-CTR(session-key, nonce)  head={keystream(skey, nonce, 12).hex()}{RESET}")
    print(f"   {DIM}c1 ^ c2 = (p1 ⊕ K) ^ (p2 ⊕ K) = p1 ^ p2{RESET}")
    print()

    print(rule("recovery"))
    tick("c1 ^ c2", speed)
    x = xor(c1, c2)
    print(f"   {DIM}c1 ^ c2: [{len(x)}B]{RESET}")
    print(hexdump(x))
    print()
    print(f"   {DIM}p1 is attacker-known (own frame) → p2 = c1 ^ c2 ^ p1{RESET}")
    recovered = xor(x, p1)
    ok = recovered == p2
    print(f"   {DIM}recovered p2: [{len(recovered)}B]{RESET}")
    print(hexdump(recovered))
    print()
    print(f"   {GRN if ok else RED}"
          f"{'recovered plaintext matches p2' if ok else 'recovery mismatch'}{RESET}")
    print()

    if not ok:
        print(f"   {RED}aborting: refusing to parse garbage{RESET}")
        return

    print(rule("token"))
    body = json.loads(recovered)
    print(kv("role", body["role"], MAG))
    print(kv("token", body["token"], RED + BOLD))
    print(f"   {DIM}bearer accepted by fixture session layer{RESET}")
    print()

    print(rule("forge"))
    tick("assemble hijack request", speed)
    print(f"   {DIM}Authorization: AX-HS/1 token={body['token'][:16]}…{RESET}")
    print(f"   {DIM}→ fixture only, request never sent{RESET}")
    print()

    print(rule("verdict"))
    print(f"   {DIM}advisory{RESET}  {YEL}{CVE_ID}{RESET}  "
          f"{DIM}[simulated — no such CVE exists]{RESET}")
    print(kv("executed", "nothing — no bytes left the process", RED))
    print(kv("elapsed", f"{time.monotonic() - t0:.3f}s  {DIM}(local){RESET}", GRY))
    print()


# --- linger --------------------------------------------------------------

def linger(speed: float) -> None:
    glyphs = "⣾⣽⣻⢿⡿⣟⣯⣷"
    sys.stdout.write(HIDE_CURSOR)
    sys.stdout.flush()
    try:
        print(f"   {DIM}session open — fixture loop, no listener, no sockets{RESET}")
        print(f"   {DIM}type 'help' · 'exit' or ctrl+c to leave{RESET}")
        print()
        for i in range(48):
            sys.stdout.write(
                f"\r   {CYA}{glyphs[i % 8]}{RESET} {DIM}waiting for next handshake…{RESET}"
            )
            sys.stdout.flush()
            time.sleep((0.05 if speed else 0.03))
        sys.stdout.write("\r" + " " * 66 + "\r")
        sys.stdout.flush()
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()

        help_text = {
            "help":   "commands: status · frames · exit",
            "status": "fixture: 0 sockets · 0 outbound · local only",
            "frames": "2 frames captured, both generated locally",
        }
        while True:
            try:
                cmd = input(f"   {YEL}sim>{RESET} ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not cmd:
                continue
            if cmd == "exit":
                break
            if cmd in help_text:
                print(f"   {DIM}{help_text[cmd]}{RESET}")
            else:
                print(f"   {DIM}unknown: '{cmd}' — try 'help'{RESET}")
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()
        print(f"   {DIM}session closed — no traffic occurred{RESET}")


# --- main ----------------------------------------------------------------

def main() -> None:
    global DIM, BOLD, RED, GRN, YEL, CYA, MAG, GRY, UMBREON_BODY, RESET

    ap = argparse.ArgumentParser(
        prog="axiom",
        description="Solana handshake nonce-reuse fixture. Offline, synthetic frames.",
    )
    ap.add_argument("--target", help="Solana address (base58)")
    ap.add_argument("--speed", type=float, default=1.0, help="0 = instant")
    ap.add_argument("--explain", action="store_true", help="explain the math, then exit")
    ap.add_argument("--art", choices=["auto", "custom", "pixel"], default="auto",
                    help="banner art: custom braille illustration (default), pixel letters, or auto")
    ap.add_argument("--no-color", action="store_true", help="disable ANSI colors")
    a = ap.parse_args()

    if a.no_color or not ANSI_OK:
        DIM = BOLD = RED = GRN = YEL = CYA = MAG = GRY = UMBREON_BODY = RESET = ""

    show_banner(art=a.art)

    if a.explain:
        explain()
        return

    addr = a.target
    if not addr:
        try:
            addr = input("Enter Solana address : ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            sys.exit(130)

    if not addr:
        print(f"{RED}error:{RESET} no address given")
        sys.exit(1)

    if not is_solana(addr):
        print(f"{YEL}[!]{RESET} '{addr}' is not base58 / 32-44 chars — continuing on the fixture anyway.")

    try:
        run(addr, a.speed)
        linger(a.speed)
    except KeyboardInterrupt:
        sys.stdout.write(SHOW_CURSOR)
        print(f"\n{DIM}interrupted{RESET}")
        sys.exit(130)


if __name__ == "__main__":
    main()