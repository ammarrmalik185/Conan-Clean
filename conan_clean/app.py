"""Tk GUI for Conan Clean."""
from __future__ import annotations

import json
import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__, core
from .widgets import Card, Chip, RoundButton, RoundEntry, RoundProgress

# ---- palette -------------------------------------------------------------
BG = "#f2f4f8"
CARD = "#ffffff"
BORDER = "#dde2ea"
TEXT = "#1b2430"
MUTED = "#6b7788"
ACCENT = "#2f6df6"
ACCENT_HOVER = "#2459d6"
ACCENT_SOFT = "#e8efff"
DANGER = "#d92d3a"
DANGER_HOVER = "#b82330"
OK = "#1f9d55"
ROW_ALT = "#f7f9fc"

NAV = "#16213e"
NAV_TEXT = "#ffffff"
NAV_MUTED = "#9fb0d0"

FONT = "Segoe UI"


def _resource(*parts: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(__file__)))
    return os.path.join(base, *parts)


def _enable_dpi() -> None:
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


class App(tk.Tk):
    def __init__(self) -> None:
        _enable_dpi()
        super().__init__()
        self.title("Conan Clean")
        self.geometry("900x780")
        self.minsize(720, 640)
        self.configure(bg=BG)
        self._set_icon()
        self._style()
        self.after(30, self._titlebar)

        self.q: queue.Queue = queue.Queue()
        self.busy = False
        self.cancel = threading.Event()
        self.mode = tk.StringVar(value="latest")
        self.project_dir = tk.StringVar()
        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", lambda *_: self._refresh_tree())
        self.items: list[str] = []
        self.kept = 0
        self.protected = 0
        self.analyzed = False

        self._build()
        self._update_state()
        self.after(100, self._poll)
        self.after(200, lambda: self._run_bg(self._check_conan))

    # ---- styling --------------------------------------------------------
    def _set_icon(self) -> None:
        try:
            ico = _resource("packaging", "assets", "icon.ico")
            if not os.path.exists(ico):
                ico = _resource("icon.ico")
            self.iconbitmap(ico)
        except Exception:
            pass

    def _style(self) -> None:
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=(FONT, 10), background=BG, foreground=TEXT)
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=CARD)
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Card.TLabel", background=CARD)
        s.configure("Muted.TLabel", background=CARD, foreground=MUTED, font=(FONT, 9))
        s.configure("H1.TLabel", font=(FONT, 18, "bold"))
        s.configure("Sub.TLabel", foreground=MUTED)
        s.configure("Step.TLabel", background=CARD, font=(FONT, 11, "bold"))
        s.configure("Chip.TLabel", background=ACCENT_SOFT, foreground=ACCENT,
                    font=(FONT, 9, "bold"), padding=(10, 3))
        s.configure("Warn.TLabel", background="#fdecee", foreground=DANGER,
                    font=(FONT, 9, "bold"), padding=(10, 3))
        s.configure("Status.TLabel", background=CARD, foreground=MUTED, padding=(14, 7))

        s.configure("TRadiobutton", background=CARD, foreground=TEXT, font=(FONT, 10, "bold"),
                    focuscolor=CARD, indicatorbackground="#ffffff", indicatorforeground=ACCENT)
        s.map("TRadiobutton", background=[("active", CARD)],
              indicatorbackground=[("selected", ACCENT), ("active", ACCENT_SOFT)],
              indicatorforeground=[("selected", "#ffffff")])

        s.configure("TButton", background="#eef1f6", foreground=TEXT, bordercolor=BORDER,
                    lightcolor="#eef1f6", darkcolor="#eef1f6", focuscolor="#eef1f6",
                    padding=(14, 7), relief="flat")
        s.map("TButton", background=[("active", "#e1e6ee"), ("disabled", "#f4f6f9")],
              foreground=[("disabled", "#a6afbc")])
        s.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                    bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT, focuscolor=ACCENT,
                    font=(FONT, 10, "bold"))
        s.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", "#b5c6ee")],
              foreground=[("disabled", "#ffffff")])
        s.configure("Danger.TButton", background=DANGER, foreground="#ffffff",
                    bordercolor=DANGER, lightcolor=DANGER, darkcolor=DANGER, focuscolor=DANGER,
                    font=(FONT, 10, "bold"))
        s.map("Danger.TButton", background=[("active", DANGER_HOVER), ("disabled", "#eeb4b9")],
              foreground=[("disabled", "#ffffff")])

        s.configure("TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, padding=6)
        s.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
              darkcolor=[("focus", ACCENT)])

        s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                    rowheight=28, borderwidth=0, font=(FONT, 10))
        s.configure("Treeview.Heading", background="#eef1f6", foreground=MUTED,
                    font=(FONT, 9, "bold"), relief="flat", padding=(8, 6))
        s.map("Treeview.Heading", background=[("active", "#e1e6ee")])
        s.map("Treeview", background=[("selected", ACCENT_SOFT)],
              foreground=[("selected", TEXT)])

        s.configure("Vertical.TScrollbar", background="#d5dbe5", troughcolor=CARD,
                    bordercolor=CARD, arrowcolor=MUTED, relief="flat")
        s.configure("Horizontal.TProgressbar", troughcolor="#e6eaf1", background=ACCENT,
                    bordercolor="#e6eaf1", lightcolor=ACCENT, darkcolor=ACCENT, thickness=8)

    def _titlebar(self) -> None:
        """Windows 11: tint the native title bar to match the header band."""
        try:
            import ctypes
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()

            def bgr(h: str) -> int:
                r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
                return r | (g << 8) | (b << 16)

            def setattr_(attr: int, val: int) -> None:
                v = ctypes.c_int(val)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))
            setattr_(20, 1)             # dark mode controls
            setattr_(33, 2)             # rounded window corners
            setattr_(34, bgr(NAV))      # border
            setattr_(35, bgr(NAV))      # caption
            setattr_(36, bgr(NAV_TEXT))  # caption text
        except Exception:
            pass

    # ---- UI -------------------------------------------------------------
    def _card(self, parent, title: str, step: str, **pack) -> tk.Frame:
        outer = Card(parent, bg=BG, fill=CARD, border=BORDER)
        outer.pack(**pack)
        card = outer.body
        head = tk.Frame(card, bg=CARD)
        head.pack(fill="x", pady=(0, 10))
        badge = Chip(head, CARD, step, kind="info", font=(FONT, 9, "bold"))
        badge.pack(side="left")
        tk.Label(head, text=title, bg=CARD, fg=TEXT, font=(FONT, 11, "bold")
                 ).pack(side="left", padx=10)
        card.head = head  # type: ignore[attr-defined]
        return card

    def _build(self) -> None:
        # header band (continues the tinted title bar)
        header = tk.Frame(self, bg=NAV)
        header.pack(fill="x")
        hin = tk.Frame(header, bg=NAV)
        hin.pack(fill="x", padx=22, pady=(4, 18))
        try:
            self._logo = tk.PhotoImage(file=_resource(
                "packaging", "assets", "Square44x44Logo.targetsize-48.png"))
            tk.Label(hin, image=self._logo, bg=NAV).pack(side="left", padx=(0, 14))
        except Exception:
            pass
        titles = tk.Frame(hin, bg=NAV)
        titles.pack(side="left")
        tk.Label(titles, text="Conan Clean", bg=NAV, fg=NAV_TEXT,
                 font=(FONT, 18, "bold")).pack(anchor="w")
        tk.Label(titles, text="Reclaim disk space from your local Conan cache", bg=NAV,
                 fg=NAV_MUTED, font=(FONT, 10)).pack(anchor="w")
        self.conan_chip = Chip(hin, NAV, "Checking Conan…", kind="dark")
        self.conan_chip.pack(side="right")

        # status bar
        self.status = tk.StringVar(value="Ready.")
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", side="bottom")
        ttk.Label(self, textvariable=self.status, style="Status.TLabel", anchor="w"
                  ).pack(fill="x", side="bottom")

        root = tk.Frame(self, bg=BG, padx=22, pady=18)
        root.pack(fill="both", expand=True)

        # step 1
        c1 = self._card(root, "Choose a cleanup mode", "1", fill="x", pady=(0, 12))
        ttk.Radiobutton(c1, variable=self.mode, value="latest", command=self._mode_changed,
                        text="Keep only the newest version of every package",
                        ).pack(anchor="w")
        ttk.Label(c1, style="Muted.TLabel", text="Older versions are queued for deletion."
                  ).pack(anchor="w", padx=(24, 0), pady=(0, 8))
        ttk.Radiobutton(c1, variable=self.mode, value="project", command=self._mode_changed,
                        text="Keep only what one project needs",
                        ).pack(anchor="w")
        ttk.Label(c1, style="Muted.TLabel",
                  text="Everything not required by the chosen project is queued for deletion."
                  ).pack(anchor="w", padx=(24, 0), pady=(0, 6))
        row = tk.Frame(c1, bg=CARD)
        row.pack(fill="x", padx=(24, 0))
        self.path_wrap = RoundEntry(row, CARD, self.project_dir)
        self.path_wrap.pack(side="left", fill="x", expand=True)
        self.path_entry = self.path_wrap.entry
        self.path_entry.configure(state="disabled")
        self.browse_btn = RoundButton(row, CARD, "Browse…", command=self._browse,
                                      state="disabled")
        self.browse_btn.pack(side="left", padx=(8, 0))

        # step 2
        c2 = self._card(root, "Review what will be deleted", "2", fill="both", expand=True,
                        pady=(0, 12))
        self.count_chip = Chip(c2.head, CARD, "")
        self.count_chip.pack(side="right")

        bar = tk.Frame(c2, bg=CARD)
        bar.pack(fill="x", pady=(0, 10))
        self.analyze_btn = RoundButton(bar, CARD, "Analyze cache", kind="accent",
                                       command=self._analyze)
        self.analyze_btn.pack(side="left")
        self.filter_wrap = RoundEntry(bar, CARD, self.filter_var, width=22)
        self.filter_wrap.pack(side="left", padx=(12, 0))
        self.filter_entry = self.filter_wrap.entry
        self._placeholder(self.filter_entry, self.filter_var, "Filter packages…")
        self.export_btn = RoundButton(bar, CARD, "Export JSON…", command=self._export)
        self.export_btn.pack(side="right")
        self.protect_btn = RoundButton(bar, CARD, "Protect selected", command=self._protect)
        self.protect_btn.pack(side="right", padx=(0, 8))

        wrap = Card(c2, bg=CARD, fill=CARD, border=BORDER, radius=12, pad=6)
        wrap.pack(fill="both", expand=True)
        inner = tk.Frame(wrap.body, bg=CARD)
        inner.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(inner, columns=("name", "version"), show="headings",
                                 selectmode="extended")
        self.tree.heading("name", text="PACKAGE", anchor="w")
        self.tree.heading("version", text="VERSION", anchor="w")
        self.tree.column("name", width=420, anchor="w")
        self.tree.column("version", width=200, anchor="w")
        self.tree.tag_configure("alt", background=ROW_ALT)
        sb = ttk.Scrollbar(inner, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_state())
        self.tree.bind("<Delete>", lambda _e: self._protect())
        self.empty = tk.Label(inner, bg=CARD, fg=MUTED, font=(FONT, 10), justify="center")

        # step 3
        c3 = self._card(root, "Clean", "3", fill="x", side="bottom")
        c3.master.pack_configure(before=c2.master)
        self.progress = RoundProgress(c3, CARD)
        self.progress.pack(fill="x", pady=(0, 12))
        brow = tk.Frame(c3, bg=CARD)
        brow.pack(fill="x")
        self.delete_btn = RoundButton(brow, CARD, "Delete queued packages", kind="danger",
                                      command=self._delete, state="disabled")
        self.delete_btn.pack(side="left")
        self.cancel_btn = RoundButton(brow, CARD, "Cancel", command=self.cancel.set,
                                      state="disabled")
        self.cancel_btn.pack(side="left", padx=8)
        tk.Label(brow, text=f"v{__version__}", bg=CARD, fg=MUTED, font=(FONT, 9)).pack(side="right")

    @staticmethod
    def _placeholder(entry: ttk.Entry, var: tk.StringVar, text: str) -> None:
        """Lightweight placeholder: shows hint when empty and unfocused."""
        state = {"showing": False}

        def show(_e=None):
            if not var.get():
                state["showing"] = True
                entry.configure(foreground=MUTED)
                entry.delete(0, "end")
                entry.insert(0, text)

        def hide(_e=None):
            if state["showing"]:
                state["showing"] = False
                entry.delete(0, "end")
                entry.configure(foreground=TEXT)

        entry.bind("<FocusIn>", hide)
        entry.bind("<FocusOut>", show)
        entry._placeholder_state = state  # type: ignore[attr-defined]
        entry.after(10, show)

    def _filter_text(self) -> str:
        if getattr(self.filter_entry, "_placeholder_state", {}).get("showing"):
            return ""
        return self.filter_var.get().strip().lower()

    # ---- state ----------------------------------------------------------
    def _mode_changed(self) -> None:
        project = self.mode.get() == "project"
        self.path_entry.configure(state="readonly" if project else "disabled")
        self.path_wrap.refresh()
        self.browse_btn.configure(state="normal" if project else "disabled")

    def _browse(self) -> None:
        d = filedialog.askdirectory(title="Folder containing conanfile.py")
        if d:
            self.project_dir.set(d)

    def _update_state(self) -> None:
        idle = not self.busy
        has = bool(self.items)
        self.analyze_btn.configure(state="normal" if idle else "disabled")
        self.delete_btn.configure(state="normal" if idle and has else "disabled")
        self.export_btn.configure(state="normal" if has else "disabled")
        self.protect_btn.configure(
            state="normal" if idle and self.tree.selection() else "disabled")
        if self.analyzed:
            self.count_chip.configure(
                text=f"{len(self.items)} to delete  ·  {self.kept + self.protected} kept")
        else:
            self.count_chip.configure(text="Not analyzed yet")

    def _refresh_tree(self) -> None:
        q = self._filter_text()
        self.tree.delete(*self.tree.get_children())
        shown = [r for r in self.items if q in r.lower()]
        for i, ref in enumerate(shown):
            name, _, ver = ref.partition("/")
            self.tree.insert("", "end", iid=ref, values=(name, ver),
                             tags=("alt",) if i % 2 else ())
        if shown:
            self.empty.place_forget()
        else:
            if not self.analyzed:
                msg = "Nothing to show yet.\nChoose a mode and click “Analyze cache”."
            elif self.items:
                msg = "No packages match your filter."
            else:
                msg = "✓  Your cache is already tidy.\nNothing is queued for deletion."
            self.empty.configure(text=msg)
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
        self._update_state()

    # ---- background work ------------------------------------------------
    def _run_bg(self, fn, *args) -> None:
        def worker():
            try:
                self.q.put(("done", fn(*args)))
            except Exception as e:  # surfaced in UI thread
                self.q.put(("error", e))
        threading.Thread(target=worker, daemon=True).start()

    def _poll(self) -> None:
        try:
            while True:
                kind, val = self.q.get_nowait()
                getattr(self, f"_on_{kind}")(val)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _set_busy(self, busy: bool, msg: str = "") -> None:
        self.busy = busy
        self._update_state()
        if msg:
            self.status.set(msg)

    def _check_conan(self):
        return ("version", core.conan_version())

    def _on_done(self, result) -> None:
        tag = result[0]
        if tag == "version":
            if result[1]:
                self.conan_chip.configure(text=str(result[1]), kind="dark")
                self.status.set("Ready.")
            else:
                self.conan_chip.configure(text="Conan not found", kind="warn_dark")
                self.status.set("Conan not found on PATH, install Conan 2.x to use this app.")
        elif tag == "analysis":
            data = result[1]
            self.items = list(data["delete_list_older_versions"])
            self.kept = data["summary"]["count_to_keep"]
            self.protected = 0
            self.analyzed = True
            self._refresh_tree()
            self._set_busy(False, "Analysis complete. Review the list, then delete.")
        elif tag == "removed":
            ok, failed, cancelled = result[1:]
            self.progress["value"] = 0
            self.cancel_btn.configure(state="disabled")
            self._refresh_tree()
            self._set_busy(False, f"Done: {ok} removed, {failed} failed"
                           + (" (cancelled)" if cancelled else "") + ".")

    def _on_error(self, e: Exception) -> None:
        self.cancel_btn.configure(state="disabled")
        self._set_busy(False, "Error.")
        messagebox.showerror("Conan Clean", str(e))

    def _on_progress(self, val) -> None:
        ref, good, _err = val
        self.progress.step(1)
        if good:
            if ref in self.items:
                self.items.remove(ref)
            if self.tree.exists(ref):
                self.tree.delete(ref)
        self.status.set(f"{'Removed' if good else 'FAILED'}: {ref}")

    # ---- actions --------------------------------------------------------
    def _analyze(self) -> None:
        mode, path = self.mode.get(), self.project_dir.get()
        if mode == "project" and not path:
            messagebox.showinfo("Conan Clean", "Choose a project folder first.")
            return
        self._set_busy(True, "Scanning Conan cache…")

        def job():
            if mode == "latest":
                return ("analysis", core.analyze_latest())
            return ("analysis", core.analyze_project(path))
        self._run_bg(job)

    def _protect(self) -> None:
        sel = set(self.tree.selection())
        if not sel or self.busy:
            return
        self.items = [r for r in self.items if r not in sel]
        self.protected += len(sel)
        self._refresh_tree()
        self.status.set(f"Protected {len(sel)} package(s).")

    def _export(self) -> None:
        f = filedialog.asksaveasfilename(defaultextension=".json",
                                         initialfile="conan_cache_analysis.json")
        if f:
            with open(f, "w", encoding="utf-8") as fh:
                json.dump({"delete_list_older_versions": list(self.items)}, fh, indent=4)

    def _delete(self) -> None:
        refs = list(self.items)
        if not refs:
            return
        if not messagebox.askyesno(
            "Confirm deletion",
            f"Permanently delete {len(refs)} package(s) from your Conan cache?\nThis cannot be undone.",
            icon="warning",
        ):
            return
        self.cancel.clear()
        self.progress.configure(maximum=len(refs), value=0)
        self._set_busy(True, "Removing packages…")
        self.cancel_btn.configure(state="normal")

        def job():
            ok, failed = core.remove_packages(
                refs,
                progress=lambda r, g, e: self.q.put(("progress", (r, g, e))),
                cancelled=self.cancel.is_set,
            )
            return ("removed", ok, failed, self.cancel.is_set())
        self._run_bg(job)


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
