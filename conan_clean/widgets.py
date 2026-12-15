"""Small canvas-drawn widgets that give the Tk UI rounded corners."""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont


def scale(w: tk.Misc) -> float:
    try:
        return w.winfo_fpixels("1i") / 96.0
    except Exception:
        return 1.0


def rrect(c: tk.Canvas, x1, y1, x2, y2, r, **kw) -> int:
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class Card(tk.Frame):
    """Rounded, bordered panel. Put children in ``.body``."""

    def __init__(self, parent, bg, fill, border, radius=14, pad=16):
        super().__init__(parent, bg=bg)
        self._fill, self._border = fill, border
        self._r = int(radius * scale(self))
        self._bgc = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self._bgc.place(x=0, y=0, relwidth=1, relheight=1)
        p = int(pad * scale(self))
        self.body = tk.Frame(self, bg=fill)
        self.body.pack(fill="both", expand=True, padx=p, pady=p)
        self._bgc.bind("<Configure>", self._draw)

    def _draw(self, e=None) -> None:
        c = self._bgc
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        rrect(c, 1, 1, w - 1, h - 1, self._r, fill=self._fill, outline=self._border)


class Chip(tk.Canvas):
    KINDS = {
        "info": ("#e8efff", "#2f6df6"),
        "warn": ("#fdecee", "#d92d3a"),
        "dark": ("#2a3b63", "#cfe0ff"),
        "warn_dark": ("#5a2430", "#ffb3bb"),
    }

    def __init__(self, parent, bg, text="", kind="info", font=("Segoe UI", 9, "bold")):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0)
        self._font = tkfont.Font(font=font)
        self._text, self._kind = text, kind
        self._draw()

    def configure(self, cnf=None, **kw):
        if "text" in kw:
            self._text = kw.pop("text")
        if "kind" in kw:
            self._kind = kw.pop("kind")
        if kw or cnf:
            super().configure(cnf, **kw)
        self._draw()

    config = configure

    def _draw(self) -> None:
        s = scale(self)
        self.delete("all")
        padx, h = int(12 * s), int(24 * s)
        w = self._font.measure(self._text) + 2 * padx
        super().configure(width=w, height=h)
        bg, fg = self.KINDS[self._kind]
        rrect(self, 0, 0, w, h, h // 2, fill=bg, outline=bg)
        self.create_text(w / 2, h / 2, text=self._text, fill=fg, font=self._font)


class RoundButton(tk.Canvas):
    KINDS = {  # bg, hover, fg, disabled bg, disabled fg, border
        "default": ("#eef1f6", "#e1e6ee", "#1b2430", "#f4f6f9", "#a6afbc", "#dde2ea"),
        "accent": ("#2f6df6", "#2459d6", "#ffffff", "#b5c6ee", "#ffffff", "#2f6df6"),
        "danger": ("#d92d3a", "#b82330", "#ffffff", "#eeb4b9", "#ffffff", "#d92d3a"),
    }

    def __init__(self, parent, bg, text, command=None, kind="default", state="normal",
                 font=("Segoe UI", 10, "bold")):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._text, self._cmd, self._kind = text, command, kind
        self._state, self._hover, self._down = state, False, False
        self._font = tkfont.Font(font=font)
        s = scale(self)
        self._bh = int(38 * s)
        self._bw = self._font.measure(text) + int(36 * s)
        super().configure(width=self._bw, height=self._bh)
        self.bind("<Enter>", lambda e: self._set(hover=True))
        self.bind("<Leave>", lambda e: self._set(hover=False, down=False))
        self.bind("<ButtonPress-1>", lambda e: self._set(down=True))
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()

    def _set(self, hover=None, down=None) -> None:
        if hover is not None:
            self._hover = hover
        if down is not None:
            self._down = down
        self._draw()

    def _release(self, e) -> None:
        was = self._down
        self._set(down=False)
        if was and self._state == "normal" and 0 <= e.x <= self._bw and 0 <= e.y <= self._bh:
            if self._cmd:
                self._cmd()

    def configure(self, cnf=None, **kw):
        if "state" in kw:
            self._state = kw.pop("state")
            super().configure(cursor="hand2" if self._state == "normal" else "arrow")
        if "text" in kw:
            self._text = kw.pop("text")
        if "command" in kw:
            self._cmd = kw.pop("command")
        if kw or cnf:
            super().configure(cnf, **kw)
        self._draw()

    config = configure

    def _draw(self) -> None:
        self.delete("all")
        bg, hov, fg, dbg, dfg, bd = self.KINDS[self._kind]
        if self._state != "normal":
            fill, tc, bd = dbg, dfg, dbg
        else:
            fill, tc = (hov if (self._hover or self._down) else bg), fg
        rrect(self, 1, 1, self._bw - 1, self._bh - 1, int(10 * scale(self)),
              fill=fill, outline=bd if self._state == "normal" and self._kind == "default" else fill)
        self.create_text(self._bw / 2, self._bh / 2 + (1 if self._down else 0), text=self._text,
                         fill=tc, font=self._font)


class RoundEntry(tk.Frame):
    """Entry inside a rounded border. The real widget is ``.entry``."""

    def __init__(self, parent, bg, textvariable, width=22, fill="#ffffff", border="#dde2ea",
                 focus="#2f6df6", fg="#1b2430", font=("Segoe UI", 10)):
        super().__init__(parent, bg=bg)
        self._fill, self._border, self._focus = fill, border, focus
        self._on = False
        s = scale(self)
        self._r = int(10 * s)
        self._c = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, height=int(38 * s))
        self._c.place(x=0, y=0, relwidth=1, relheight=1)
        self.entry = tk.Entry(self, textvariable=textvariable, width=width, relief="flat", bd=0,
                              bg=fill, fg=fg, font=font, insertbackground=fg,
                              disabledbackground="#f4f6f9", readonlybackground=fill,
                              disabledforeground="#a6afbc", highlightthickness=0)
        self.entry.pack(fill="x", padx=int(12 * s), pady=int(9 * s))
        self._c.bind("<Configure>", self._draw)
        self.entry.bind("<FocusIn>", lambda e: self._focused(True), add="+")
        self.entry.bind("<FocusOut>", lambda e: self._focused(False), add="+")

    def _focused(self, on: bool) -> None:
        self._on = on
        self._draw()

    def _draw(self, e=None) -> None:
        c = self._c
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        rrect(c, 1, 1, w - 1, h - 1, self._r, fill=self._fill,
              outline=self._focus if self._on else self._border, width=2 if self._on else 1)
        # disabled look follows the entry state
        dis = str(self.entry.cget("state")) == "disabled"
        if dis:
            c.delete("all")
            rrect(c, 1, 1, w - 1, h - 1, self._r, fill="#f4f6f9", outline=self._border)

    def refresh(self) -> None:
        self._draw()


class RoundProgress(tk.Canvas):
    def __init__(self, parent, bg, trough="#e6eaf1", color="#2f6df6", height=10):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0,
                         height=int(height * scale(self)))
        self._trough, self._color = trough, color
        self._value, self._max = 0.0, 100.0
        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        rrect(self, 0, 0, w, h, h // 2, fill=self._trough, outline=self._trough)
        frac = 0 if self._max <= 0 else max(0.0, min(1.0, self._value / self._max))
        if frac > 0:
            rrect(self, 0, 0, max(h, w * frac), h, h // 2, fill=self._color, outline=self._color)

    def configure(self, cnf=None, **kw):
        if "maximum" in kw:
            self._max = float(kw.pop("maximum"))
        if "value" in kw:
            self._value = float(kw.pop("value"))
        if kw or cnf:
            super().configure(cnf, **kw)
        self._draw()

    config = configure

    def __setitem__(self, key, val):
        if key == "value":
            self._value = float(val)
            self._draw()
        else:
            super().__setitem__(key, val)

    def step(self, amount=1) -> None:
        self._value += amount
        self._draw()
