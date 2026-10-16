import tkinter as tk
from tkinter import ttk

import batch_fields as bf
from i18n import t
from ui.helpers_ui import _fmt_num
from ui import dialog_sizing

_ALL_TYPES = ("roughing", "finishing", "cutting", "bending", "point")


class BatchEditDialog(tk.Toplevel):
    """Batch parameter edit (#67, every field since 2026-10-16).

    One parameter + one operation applied to all target ops at once:
      number   += Δ / = value / ×= factor   (typed)
      on/off   = on / off                   (dropdown)
      choice   = one of the field's values  (dropdown)
    A live old→new preview table updates as the value changes; ops the
    parameter doesn't apply to (or locked ones) are shown greyed as skipped.
    Nothing is written until Apply — which the owner (ProgramTab._apply_batch)
    wraps in a single #66 undo snapshot, so one Ctrl+Z reverts the whole batch.
    """

    def __init__(self, parent, program_tab, targets, options):
        super().__init__(parent)
        self.pt = program_tab
        self.targets = targets          # sorted op indices
        self.options = options          # [(key, label)]
        self._changes = {}

        self.title(t("dlg_batch_title").format(n=len(targets)))
        dialog_sizing.fit(self, 560, 440)
        self.transient(parent)
        self.grab_set()
        self.focus_force()

        self._create_widgets()
        self._on_param_change()

    # ------------------------------------------------------------------
    def _create_widgets(self):
        f_top = ttk.Frame(self)
        f_top.pack(fill="x", padx=10, pady=(10, 4))

        ttk.Label(f_top, text=t("lbl_batch_param")).pack(side="left")
        self._labels = [lbl for _k, lbl in self.options]
        self.cmb_param = ttk.Combobox(f_top, values=self._labels,
                                      state="readonly", width=30, height=25)
        self.cmb_param.current(0)
        self.cmb_param.pack(side="left", padx=(4, 12))
        self.cmb_param.bind("<<ComboboxSelected>>", lambda e: self._on_param_change())

        f_mode = ttk.Frame(self)
        f_mode.pack(fill="x", padx=10, pady=2)
        self.var_mode = tk.StringVar(value="add")
        self._mode_rbs = {}
        for val, key in (("add", "rb_batch_add"),
                         ("set", "rb_batch_set"),
                         ("scale", "rb_batch_scale")):
            rb = ttk.Radiobutton(f_mode, text=t(key), value=val, variable=self.var_mode,
                                 command=self._refresh_preview)
            rb.pack(side="left", padx=(0, 10))
            self._mode_rbs[val] = rb

        ttk.Label(f_mode, text=t("lbl_batch_value")).pack(side="left", padx=(12, 4))
        self.var_value = tk.StringVar(value="")
        # Typed value for numbers, a dropdown for on/off and choice fields —
        # both live in the same slot, only one is packed at a time.
        self._f_val = ttk.Frame(f_mode)
        self._f_val.pack(side="left")
        self.ent_value = ttk.Entry(self._f_val, textvariable=self.var_value, width=10)
        self.ent_value.bind("<KeyRelease>", lambda e: self._refresh_preview())
        self.cmb_value = ttk.Combobox(self._f_val, state="readonly", width=18)
        self.cmb_value.bind("<<ComboboxSelected>>", lambda e: self._refresh_preview())
        self._choice_vals = []

        # Preview: one row per target op, old -> new (or the skip reason).
        f_prev = ttk.Frame(self)
        f_prev.pack(fill="both", expand=True, padx=10, pady=(6, 4))
        cols = ("Op", "Type", "Old", "New")
        self.tree = ttk.Treeview(f_prev, columns=cols, show="headings", height=10)
        self.tree.heading("Op", text="#");             self.tree.column("Op", width=40, anchor="center")
        self.tree.heading("Type", text=t("col_type")); self.tree.column("Type", width=90)
        self.tree.heading("Old", text=t("col_batch_old")); self.tree.column("Old", width=130, anchor="center")
        self.tree.heading("New", text=t("col_batch_new")); self.tree.column("New", width=130, anchor="center")
        self.tree.tag_configure("skip", foreground="#9e9e9e")
        sb = ttk.Scrollbar(f_prev, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        self.lbl_status = ttk.Label(self, text="", foreground="#555")
        self.lbl_status.pack(fill="x", padx=10)

        f_btn = ttk.Frame(self)
        f_btn.pack(fill="x", padx=10, pady=(4, 10))
        ttk.Button(f_btn, text=t("vc_close"), command=self.destroy).pack(side="right", padx=(4, 0))
        self.btn_apply = ttk.Button(f_btn, text=t("vc_apply"),
                                    command=self._apply, state="disabled")
        self.btn_apply.pack(side="right")

    # ------------------------------------------------------------------
    def _current_key(self):
        i = self.cmb_param.current()
        return self.options[i][0] if 0 <= i < len(self.options) else self.options[0][0]

    def _kind(self):
        return bf.kind(self._current_key())

    def _fmt(self, key, v):
        """Old/new cell text for any kind."""
        k = bf.kind(key)
        if v is None:
            return "—"
        if k == bf.BOOL:
            return t("opt_on") if v else t("opt_off")
        if k == bf.CHOICE:
            for val, lk in self._value_list(key):
                if val == v:
                    return t(lk) if lk else str(val)
            return str(v)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return _fmt_num(v)
        return "—"

    def _value_list(self, key):
        if bf.kind(key) == bf.BOOL:
            return [(True, "opt_on"), (False, "opt_off")]
        ids = [tl.get("id") for tl in (getattr(self.pt.ui_root, "tool_library", None) or [])
               if tl.get("id")]
        return bf.choice_values(key, tool_ids=ids)

    def _on_param_change(self):
        """Swap the value widget to fit the field: typed number or dropdown."""
        key = self._current_key()
        kd = bf.kind(key)
        for w in self._f_val.winfo_children():
            w.pack_forget()
        if kd == bf.NUMBER:
            for rb in self._mode_rbs.values():
                rb.state(["!disabled"])
            self.ent_value.pack(side="left")
            self.ent_value.focus_set()
        else:
            # On/off and choice fields can only be SET — there is no "+2" of
            # a direction.
            self.var_mode.set("set")
            for m, rb in self._mode_rbs.items():
                rb.state(["!disabled"] if m == "set" else ["disabled"])
            self._choice_vals = self._value_list(key)
            self.cmb_value.config(values=[t(lk) if lk else str(v)
                                          for v, lk in self._choice_vals])
            self.cmb_value.set("")
            self.cmb_value.pack(side="left")
        self._refresh_preview()

    def _parse_value(self):
        if self._kind() != bf.NUMBER:
            i = self.cmb_value.current()
            return self._choice_vals[i][0] if 0 <= i < len(self._choice_vals) else None
        raw = self.var_value.get().strip().replace(",", ".")
        if not raw:
            return None
        try:
            return float(raw)
        except ValueError:
            return None

    def _refresh_preview(self):
        key = self._current_key()
        mode = self.var_mode.get()
        value = self._parse_value()
        ops = self.pt.app.params.get("operations", [])
        universe = {ot: self.pt._universe_for(ot) for ot in _ALL_TYPES}

        for item in self.tree.get_children():
            self.tree.delete(item)
        self._changes = {}

        if value is None:
            # No/invalid value yet: show the old values so the operator sees
            # what the batch would start from; Apply stays disabled.
            for i in self.targets:
                op = ops[i]
                self.tree.insert("", "end", values=(i + 1, op.get("type", "?").upper(),
                                                    self._fmt(key, bf.current_value(op, key, self.pt.app.params)), "—"))
            self.btn_apply.config(state="disabled")
            self.lbl_status.config(text=t("lbl_batch_novalue"))
            return

        if self._kind() == bf.NUMBER:
            changes, skipped = self.pt._batch_compute(ops, self.targets, key, mode,
                                                      value, universe)
        else:
            changes, skipped = bf.compute_set(ops, self.targets, key, value, universe,
                                              can_apply=self.pt._batch_can_apply,
                                              params=self.pt.app.params)
        self._changes = changes
        reasons = {"na": "lbl_batch_skip_na", "nobase": "lbl_batch_skip_nobase",
                   "blocked": "lbl_batch_skip_blocked", "locked": "lbl_batch_skip_locked"}
        for i in self.targets:
            op = ops[i]
            typ = op.get("type", "?").upper()
            if i in changes:
                old, new = changes[i]
                self.tree.insert("", "end", values=(
                    i + 1, typ, self._fmt(key, old), self._fmt(key, new)))
            elif i in skipped:
                self.tree.insert("", "end", tags=("skip",),
                                 values=(i + 1, typ, t(reasons.get(skipped[i], "lbl_batch_skip_na")), "—"))
            else:
                # Already has this value: nothing to do on this row.
                cur = self._fmt(key, bf.current_value(op, key, self.pt.app.params))
                self.tree.insert("", "end", tags=("skip",), values=(i + 1, typ, cur, cur))
        self.btn_apply.config(state="normal" if changes else "disabled")
        self.lbl_status.config(
            text=t("lbl_batch_summary").format(n=len(changes), s=len(skipped)))

    def _apply(self):
        if not self._changes:
            return
        self.pt._apply_batch(self._current_key(), self._changes)
        self.destroy()
