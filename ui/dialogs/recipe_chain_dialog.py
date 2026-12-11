# -*- coding: utf-8 -*-
"""SCL export as a recipe chain: which slots, and where to split.

Opened by ``export_scl_action`` instead of the DB-name question when
Machine ▸ PLC ▸ "Recipe chain" is on (recipe_chain.py, user decisions
2026-12-10):

* the user picks the FIRST slot and HOW MANY slots;
* the point reduction follows that budget (``compute`` runs the chain
  auto-tune when auto-tune is on) — enough slots keeps full resolution;
* split points are automatic, and each can be moved here with a drop-down of
  the op/pass starts that still leave the rest of the program room;
* the choices are remembered with the program (``params["plc_chain_export"]``).

``compute(slots)`` is supplied by the caller and returns a dict with at least
``program`` (recipe_chain.ChainProgram or None), ``lines``, ``status``,
``tolerance``, ``message`` (one line for the operator, may be ""). It is
cached per slot count: an auto-tune is a few seconds, not a keystroke.

``result`` = ``{'title', 'first_slot', 'slots', 'splits', 'computed'}`` or None.
"""
import tkinter as tk
from tkinter import ttk

from i18n import t
from ui import dialog_sizing
from recipe_chain import PLC_SLOT_COUNT, stage_title


class RecipeChainDialog(tk.Toplevel):

    def __init__(self, parent, compute, cap, title, first_slot=1, slots=2,
                 saved_splits=None):
        super().__init__(parent)
        self.result = None
        self._compute = compute
        self._cap = int(cap)
        self._cache = {}
        self._saved = list(saved_splits or [])
        self._splits = []
        self._cur = None
        self._after = None

        self.title(t("dlg_chain_title"))
        self.transient(parent)

        # Button bar FIRST, packed at the bottom, so it can never be pushed off
        # a small screen (project_dialog_sizing).
        bar = ttk.Frame(self)
        bar.pack(side="bottom", fill="x", padx=12, pady=12)
        self.btn_ok = ttk.Button(bar, text=t("dlg_chain_ok"), command=self._ok)
        self.btn_ok.pack(side="right", padx=(6, 0))
        ttk.Button(bar, text=t("btn_cancel"), command=self._cancel).pack(side="right")

        ttk.Label(self, text=t("dlg_chain_info"), wraplength=520, justify="left",
                  foreground="#555").pack(fill="x", padx=12, pady=(12, 8))

        grid = ttk.Frame(self)
        grid.pack(fill="x", padx=12)
        self.var_title = tk.StringVar(value=title)
        self.var_first = tk.StringVar(value=str(int(first_slot)))
        self.var_slots = tk.StringVar(value=str(int(slots)))
        ttk.Label(grid, text=t("dlg_chain_name")).grid(row=0, column=0, sticky="w", pady=3)
        ttk.Entry(grid, textvariable=self.var_title, width=22).grid(
            row=0, column=1, columnspan=3, sticky="w", padx=(8, 0))
        ttk.Label(grid, text=t("dlg_chain_first")).grid(row=1, column=0, sticky="w", pady=3)
        ttk.Spinbox(grid, from_=1, to=PLC_SLOT_COUNT, textvariable=self.var_first,
                    width=5).grid(row=1, column=1, sticky="w", padx=(8, 0))
        ttk.Label(grid, text=t("dlg_chain_count")).grid(row=1, column=2, sticky="w",
                                                        padx=(16, 0))
        ttk.Spinbox(grid, from_=1, to=PLC_SLOT_COUNT, textvariable=self.var_slots,
                    width=5).grid(row=1, column=3, sticky="w", padx=(8, 0))

        self.lbl_budget = tk.Label(self, text="", justify="left", anchor="w",
                                   font=("Arial", 9), fg="#0b5a2b", wraplength=520)
        self.lbl_budget.pack(fill="x", padx=12, pady=(10, 0))
        self.lbl_warn = tk.Label(self, text="", justify="left", anchor="w",
                                 font=("Arial", 8), fg="#a33", wraplength=520)
        self.lbl_warn.pack(fill="x", padx=12, pady=(2, 0))

        self.f_rows = ttk.Frame(self)
        self.f_rows.pack(fill="x", padx=12, pady=(8, 0))

        self.var_first.trace_add("write", lambda *_: self._render())
        self.var_slots.trace_add("write", lambda *_: self._schedule())
        self.var_title.trace_add("write", lambda *_: self._render())

        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda e: self._cancel())
        dialog_sizing.fit(self, 560, 360, parent=parent)
        try:
            self.grab_set()
        except Exception:
            pass
        self._recompute()
        self.wait_window(self)

    # -- reading the fields ------------------------------------------------
    def _ints(self):
        try:
            first = int(self.var_first.get())
            slots = int(self.var_slots.get())
        except (TypeError, ValueError):
            return None
        if not (1 <= first <= PLC_SLOT_COUNT and 1 <= slots <= PLC_SLOT_COUNT):
            return None
        return first, slots

    def _schedule(self):
        # An auto-tune per keystroke would freeze the window while typing "10".
        if self._after:
            try:
                self.after_cancel(self._after)
            except Exception:
                pass
        self._after = self.after(500, self._recompute)

    def _recompute(self):
        self._after = None
        vals = self._ints()
        if vals is None:
            self._cur = None
            self._render()
            return
        slots = vals[1]
        if slots not in self._cache:
            self.lbl_budget.config(text=t("dlg_chain_working"))
            self.lbl_warn.config(text="")
            self.btn_ok.config(state="disabled")
            self.config(cursor="watch")
            self.update_idletasks()
            try:
                self._cache[slots] = self._compute(slots)
            finally:
                self.config(cursor="")
        self._cur = self._cache[slots]
        prog = self._cur.get("program")
        if prog is not None:
            self._splits, _ = prog.plan(self._cap, slots, self._saved)
            self._splits = self._splits or []
        else:
            self._splits = []
        self._render()

    # -- drawing -------------------------------------------------------------
    def _render(self):
        for w in self.f_rows.winfo_children():
            w.destroy()
        vals = self._ints()
        cur = self._cur
        if vals is None:
            self.lbl_budget.config(text=t("dlg_chain_bad"))
            self.lbl_warn.config(text="")
            self.btn_ok.config(state="disabled")
            return
        first, slots = vals
        if cur is None:
            self.btn_ok.config(state="disabled")
            return
        prog = cur.get("program")
        need = prog.stages_needed(self._cap) if prog is not None else None
        fits = prog is not None and need is not None and need <= slots
        self.lbl_budget.config(text=t("dlg_chain_budget").format(
            slots=slots, cap=self._cap, lines=cur.get("lines", 0)) +
            ("\n" + cur["message"] if cur.get("message") else ""))

        warn = []
        if not fits:
            warn.append(t("dlg_chain_nofit").format(
                slots=slots, need=need if need is not None else "—"))
        else:
            stages = len(self._splits) + 1
            if stages < slots:
                warn.append(t("dlg_chain_fewer").format(n=stages, slots=slots))
            if first + stages - 1 > PLC_SLOT_COUNT:
                warn.append(t("dlg_chain_past_end").format(
                    last=first + stages - 1, max=PLC_SLOT_COUNT))
                fits = False
        if cur.get("warning"):
            warn.append(cur["warning"])
        self.lbl_warn.config(text="\n".join(warn))
        self.btn_ok.config(state="normal" if fits else "disabled")
        if not fits:
            return

        costs = prog.stage_costs(self._splits)
        stages = len(costs)
        pts = [None] + list(self._splits) + [None]
        title = self.var_title.get()
        for k in range(stages):
            row = ttk.Frame(self.f_rows)
            row.pack(fill="x", pady=1)
            a, b = pts[k], pts[k + 1]
            frm = a.label() if a else t("dlg_chain_start")
            to = t("dlg_chain_end") if b is None else t("dlg_chain_before").format(w=b.label())
            tk.Label(row, font=("Consolas", 9), anchor="w", justify="left",
                     text=f"DB_RecipeProgram{first + k:<2}  "
                          f"'{stage_title(title, k + 1, stages)}'  "
                          f"{costs[k]:>4}/{self._cap}  {frm} … {to}").pack(side="left")
            if b is None:
                continue
            opts = prog.options(self._cap, slots, a, k)
            if b not in opts:
                opts.append(b)
            opts.sort(key=lambda s: s.index)
            labels = [t("dlg_chain_opt").format(
                w=s.label(), n=prog.cost(a, s),
                auto=(" " + t("dlg_chain_auto")) if self._is_auto(k, s) else "")
                for s in opts]
            var = tk.StringVar(value=labels[opts.index(b)])
            cb = ttk.Combobox(row, values=labels, textvariable=var,
                              state="readonly", width=30)
            cb.pack(side="right")
            cb.bind("<<ComboboxSelected>>",
                    lambda e, k=k, opts=opts, cb=cb: self._pick(k, opts[cb.current()]))
        dialog_sizing.fit(self, 560, 360)

    def _is_auto(self, k, s):
        prog = self._cur.get("program")
        prev = self._splits[k - 1] if k > 0 else None
        slots = self._ints()[1]
        rest = prog.greedy(self._cap, prev, limit=slots - k)
        return bool(rest) and rest[0] is s

    def _pick(self, k, split):
        """Move split ``k``; everything after it is re-planned automatically."""
        prog = self._cur.get("program")
        slots = self._ints()[1]
        head = self._splits[:k] + [split]
        rest = prog.greedy(self._cap, split, limit=slots - k - 1)
        if rest is None:
            return
        self._splits = head + rest
        self._saved = [s.key for s in self._splits]
        self._render()

    # -- buttons -------------------------------------------------------------
    def _ok(self):
        vals = self._ints()
        if vals is None or self._cur is None or str(self.btn_ok.cget("state")) == "disabled":
            return
        first, slots = vals
        self.result = {
            "title": self.var_title.get().strip() or "Program",
            "first_slot": first,
            "slots": slots,
            "splits": list(self._splits),
            "computed": self._cur,
        }
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()
