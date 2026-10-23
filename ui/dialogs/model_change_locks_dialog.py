# -*- coding: utf-8 -*-
"""Asked before a DIFFERENT STEP is loaded while some rows are locked.

A locked row sends frozen points to the PLC (pass_lock.py). Those points were
made on the old mandrel; on a new one they can run into the part. The operator
chooses here what may follow the new model (user decision 2026-10-24):

    Clearance   the locked rows are recalculated on the new mandrel surface and
                locked again — settings and PLC tolerance stay as tested
or unlocks the rows, or cancels the load. The sheet radius is NOT chosen here:
it is the Process tab's Sheet radius (manual or suggested) for the whole
program; this window only says what it will be (`sheet_line`). Natural size (no fixed geometry), so
DPI scaling cannot clip it; the button bar is packed bottom-first anyway.

`ask(parent, rows, old_name, new_name, sheet_line="")` -> None (cancel) or
{"action": "keep" | "unlock", "clearance": bool}.
"""
import tkinter as tk

from i18n import t


def ask(parent, rows, old_name, new_name, sheet_line=""):
    win = tk.Toplevel(parent)
    win.title(t("mcl_title"))
    win.resizable(False, False)
    win.transient(parent)
    res = {"value": None}
    var_clear = tk.BooleanVar(value=True)

    def _close(action):
        if action is not None:
            res["value"] = {"action": action,
                            "clearance": bool(var_clear.get())}
        win.grab_release()
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", lambda: _close(None))

    bar = tk.Frame(win, padx=16, pady=12)
    bar.pack(side="bottom", fill="x")
    tk.Button(bar, text=t("mcl_btn_cancel"), width=12,
              command=lambda: _close(None)).pack(side="right", padx=(6, 0))
    tk.Button(bar, text=t("mcl_btn_unlock"),
              command=lambda: _close("unlock")).pack(side="right", padx=(6, 0))
    tk.Button(bar, text=t("mcl_btn_keep"), font=("Segoe UI", 9, "bold"),
              command=lambda: _close("keep")).pack(side="right")

    body = tk.Frame(win, padx=20, pady=16)
    body.pack(side="top", fill="both", expand=True)
    row_txt = ", ".join(str(i + 1) for i in rows)
    tk.Label(body, text=t("mcl_intro").format(n=len(rows), rows=row_txt,
                                              old=old_name, new=new_name),
             justify="left", anchor="w", wraplength=520,
             font=("Segoe UI", 10)).pack(fill="x")
    tk.Label(body, text=t("mcl_question"), justify="left", anchor="w",
             font=("Segoe UI", 10, "bold")).pack(fill="x", pady=(12, 4))
    tk.Checkbutton(body, text=t("mcl_chk_clearance"), variable=var_clear,
                   anchor="w", justify="left", wraplength=500).pack(fill="x")
    if sheet_line:
        tk.Label(body, text=sheet_line, justify="left", anchor="w", fg="#004488",
                 wraplength=520).pack(fill="x", pady=(8, 0))
    tk.Label(body, text=t("mcl_stays"), justify="left", anchor="w", fg="#555",
             wraplength=520).pack(fill="x", pady=(10, 0))
    lbl_warn = tk.Label(body, text="", justify="left", anchor="w", fg="#c00000",
                        font=("Segoe UI", 10, "bold"), wraplength=520)
    lbl_warn.pack(fill="x", pady=(10, 0))

    def _warn(*_):
        lbl_warn.config(text="" if var_clear.get() else t("mcl_warn_old_points"))
    var_clear.trace_add("write", _warn)
    _warn()

    win.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - win.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - win.winfo_reqheight()) // 3
    win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    win.grab_set()
    win.focus_set()
    parent.wait_window(win)
    return res["value"]
