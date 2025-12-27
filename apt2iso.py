# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional


# -----------------------------
# Etat du post-processeur
# -----------------------------
@dataclass
class State:
    # "RAPID" -> G0, "LINEAR" -> G1
    motion: str = "RAPID"

    # états usuels
    feed: Optional[float] = None
    spindle: Optional[float] = None
    spindle_dir: Optional[str] = None  # "CW" / "CCW"
    tool: Optional[int] = None
    coolant: bool = False

    # dernière position connue
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    # meta
    line_no: int = 0


# -----------------------------
# Outils formatage ISO
# -----------------------------
def fmt(n: float) -> str:
    s = f"{n:.3f}".rstrip("0").rstrip(".")
    return s if s else "0"


class IsoWriter:
    def __init__(self) -> None:
        self.out: list[str] = []
        self.last_f: Optional[float] = None
        self.last_s: Optional[float] = None

    def emit(self, line: str) -> None:
        self.out.append(line)

    def comment(self, text: str) -> None:
        self.emit(f"({text})")

    def header(self) -> None:
        self.emit("%")
        self.emit("G17 G21 G90")  # plan XY, mm, absolu
        self.emit("G94")          # avance en mm/min

    def footer(self) -> None:
        self.emit("M30")
        self.emit("%")

    def set_feed(self, f: float) -> None:
        if self.last_f != f:
            self.emit(f"F{fmt(f)}")
            self.last_f = f

    def set_spindle(self, s: float, direction: str) -> None:
        if self.last_s != s:
            self.emit(f"S{fmt(s)}")
            self.last_s = s
        self.emit("M3" if direction == "CW" else "M4")

    def spindle_stop(self) -> None:
        self.emit("M5")

    def coolant_on(self) -> None:
        self.emit("M8")

    def coolant_off(self) -> None:
        self.emit("M9")

    def tool_change(self, t: int) -> None:
        self.emit(f"T{t} M6")

    def move(self, mode: str, x=None, y=None, z=None) -> None:
        g = "G0" if mode == "RAPID" else "G1"
        parts = [g]
        if x is not None:
            parts.append(f"X{fmt(x)}")
        if y is not None:
            parts.append(f"Y{fmt(y)}")
        if z is not None:
            parts.append(f"Z{fmt(z)}")
        self.emit(" ".join(parts))


# -----------------------------
# Parsing APT (rigide)
# -----------------------------
def strip_comments(line: str) -> str:
    s = line.rstrip("\n")
    for marker in ("!", "#", "//"):
        if marker in s:
            s = s.split(marker, 1)[0]
    return s.strip()


def parse_keyword_and_rhs(line: str) -> tuple[Optional[str], str]:
    s = strip_comments(line)
    if not s:
        return None, ""

    if "/" in s:
        key, rhs = s.split("/", 1)
        return key.strip().upper(), rhs.strip()

    # fallback format "KEY args"
    head, _, tail = s.partition(" ")
    return head.strip().upper(), tail.strip()


def csv_floats(rhs: str) -> list[float]:
    return [float(x.strip()) for x in rhs.split(",") if x.strip()]


def csv_tokens(rhs: str) -> list[str]:
    return [x.strip() for x in rhs.split(",") if x.strip()]


# -----------------------------
# Handlers APT -> ISO
# -----------------------------
Handler = Callable[[str, str, State, IsoWriter], None]


def h_fedrat(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    f = float(rhs)
    st.feed = f
    iso.set_feed(f)


def h_spindl(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    toks = [t.upper() for t in csv_tokens(rhs)]
    if not toks:
        return

    s = float(toks[0])
    if any(t in ("CLW", "CW", "M3") for t in toks[1:]):
        direction = "CW"
    elif any(t in ("CCLW", "CCW", "M4") for t in toks[1:]):
        direction = "CCW"
    else:
        direction = "CW"

    st.spindle = s
    st.spindle_dir = direction
    iso.set_spindle(s, direction)


def h_spstop(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    st.spindle = None
    st.spindle_dir = None
    iso.spindle_stop()


def h_coolnt(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    cmd = rhs.strip().upper()
    if cmd == "ON":
        st.coolant = True
        iso.coolant_on()
    elif cmd == "OFF":
        st.coolant = False
        iso.coolant_off()
    else:
        iso.comment(f"COOLNT non reconnu: {rhs}")


def h_toolno(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    t = int(float(rhs))  # tolère "12." etc.
    st.tool = t
    iso.tool_change(t)


def h_rapid(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    st.motion = "RAPID"


def h_linear(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    st.motion = "LINEAR"


def h_goto(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    vals = csv_floats(rhs)
    x = vals[0] if len(vals) >= 1 else None
    y = vals[1] if len(vals) >= 2 else None
    z = vals[2] if len(vals) >= 3 else None

    if x is not None:
        st.x = x
    if y is not None:
        st.y = y
    if z is not None:
        st.z = z

    iso.move(st.motion, x=x, y=y, z=z)


def h_fini(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    iso.footer()


def h_default(keyword: str, rhs: str, st: State, iso: IsoWriter) -> None:
    iso.comment(f"NON GERE: {keyword}/{rhs}".strip())


DISPATCH: dict[str, Handler] = {
    "FEDRAT": h_fedrat,
    "SPINDL": h_spindl,
    "SPSTOP": h_spstop,
    "COOLNT": h_coolnt,
    "TOOLNO": h_toolno,
    "TOOL":   h_toolno,
    "RAPID":  h_rapid,
    "LINEAR": h_linear,
    "GOTO":   h_goto,
    "FINI":   h_fini,
}


def apt_to_iso_lines(apt_lines: list[str]) -> list[str]:
    st = State()
    iso = IsoWriter()
    iso.header()

    for i, line in enumerate(apt_lines, start=1):
        st.line_no = i
        key, rhs = parse_keyword_and_rhs(line)
        if key is None:
            continue

        handler = DISPATCH.get(key, h_default)
        handler(key, rhs, st, iso)

        if key == "FINI":
            break

    # Sécurité: si pas de FINI, on termine quand même
    if not iso.out or iso.out[-1] != "%":
        if "M30" not in iso.out[-5:]:
            iso.footer()

    return iso.out


def convert_file(in_path: str, out_path: str) -> None:
    with open(in_path, "r", encoding="utf-8", errors="replace") as f:
        apt_lines = f.readlines()

    iso_lines = apt_to_iso_lines(apt_lines)

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(iso_lines) + "\n")
