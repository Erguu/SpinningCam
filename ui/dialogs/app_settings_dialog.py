# -*- coding: utf-8 -*-
"""Settings (menu bar, next to View): SoftSpinner's own settings on this PC
(2026-10-28).

Not machine settings (Machine tab) and not program settings: nothing here
is saved into a .ssp ("pref_" keys, see unsaved_changes.py / main.py).

    0  Language        EN / TR / ES (was its own menu); applied on OK
    1  Backup copies   on/off, folder (+ Open folder), every N minutes,
                       keep N copies of each kind        -> autosave.py
    2  Start folders   where Open Project / Load Model / Export start
                       looking ("" = Windows' last-used folder, as before)
    3  Hidden messages show the "Don't show again" warnings again; What's New
    4  Problem files   open the folder with the log file

``ask(parent, params, base, on_reset_messages, on_whats_new, language)``
returns the "pref_" values + "language" on OK, or None on Cancel. The buttons of
sections 3 and 4 act at once (they change no setting).

Natural size, button bar packed bottom-first (project_dialog_sizing).
"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox

import autosave
from i18n import t, LANGUAGES, LANGUAGE_NAMES

START_KINDS = (("project", "set_start_project"),
               ("model", "set_start_model"),
               ("export", "set_start_export"))


def open_folder(path):
    try:
        os.makedirs(path, exist_ok=True)
        os.startfile(path)                       # Windows Explorer
    except Exception as e:
        messagebox.showerror(t("set_title"), f"{path}\n\n{e}")


def validate(values, base):
    """'' when the values can be used, else what is wrong (for the operator)."""
    lo, hi = autosave.MINUTES_RANGE
    try:
        m = int(str(values["pref_backup_minutes"]).strip())
    except ValueError:
        m = None
    if m is None or not lo <= m <= hi:
        return t("set_err_minutes").format(lo=lo, hi=hi)
    lo, hi = autosave.KEEP_RANGE
    try:
        k = int(str(values["pref_backup_keep"]).strip())
    except ValueError:
        k = None
    if k is None or not lo <= k <= hi:
        return t("set_err_keep").format(lo=lo, hi=hi)
    if values["pref_backup_on"]:
        folder = values["pref_backup_dir"].strip() or autosave.default_dir(base)
        why = autosave.check_folder(folder)
        if why:
            return t("set_err_folder").format(path=folder, why=why)
    for kind, _lbl in START_KINDS:
        d = values[f"pref_start_dir_{kind}"].strip()
        if d and not os.path.isdir(d):
            return t("set_err_start").format(path=d)
    return ""


def ask(parent, params, base, on_reset_messages=None, on_whats_new=None, language=None):
    on, _f, minutes, keep = autosave.settings(params, base)
    win = tk.Toplevel(parent)
    win.title(t("set_title"))
    win.resizable(False, False)
    win.transient(parent)
    res = {"value": None}

    v_lang = tk.StringVar(value=language or LANGUAGES[0])
    v_on = tk.BooleanVar(value=on)
    v_dir = tk.StringVar(value=params.get("pref_backup_dir", "") or "")
    v_min = tk.StringVar(value=str(minutes))
    v_keep = tk.StringVar(value=str(keep))
    v_start = {k: tk.StringVar(value=params.get(f"pref_start_dir_{k}", "") or "")
               for k, _l in START_KINDS}

    def _values():
        out = {"pref_backup_on": bool(v_on.get()),
               "pref_backup_dir": v_dir.get().strip(),
               "pref_backup_minutes": v_min.get(),
               "pref_backup_keep": v_keep.get()}
        for k, _l in START_KINDS:
            out[f"pref_start_dir_{k}"] = v_start[k].get().strip()
        out["language"] = v_lang.get()
        return out

    def _ok():
        vals = _values()
        err = validate(vals, base)
        if err:
            messagebox.showerror(t("set_title"), err, parent=win)
            return
        vals["pref_backup_minutes"] = int(str(vals["pref_backup_minutes"]).strip())
        vals["pref_backup_keep"] = int(str(vals["pref_backup_keep"]).strip())
        res["value"] = vals
        _close()

    def _close():
        win.grab_release()
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda _e: _close())

    bar = tk.Frame(win, padx=16, pady=12)
    bar.pack(side="bottom", fill="x")
    tk.Button(bar, text=t("uns_btn_cancel"), width=10, command=_close).pack(side="right", padx=(6, 0))
    tk.Button(bar, text="OK", width=10, font=("Segoe UI", 9, "bold"),
              command=_ok).pack(side="right")

    body = tk.Frame(win, padx=16, pady=12)
    body.pack(side="top", fill="both", expand=True)
    note = dict(fg="#555", justify="left", anchor="w", wraplength=560)

    def _browse(var, title):
        start = var.get().strip()
        d = filedialog.askdirectory(parent=win, title=title,
                                    initialdir=start if os.path.isdir(start) else base)
        if d:
            var.set(os.path.normpath(d))

    # 0 ── language
    f0 = tk.LabelFrame(body, text=" " + t("menu_language") + " ", padx=10, pady=8)
    f0.pack(fill="x", pady=(0, 10))
    for code in LANGUAGES:
        tk.Radiobutton(f0, text=LANGUAGE_NAMES[code], value=code,
                       variable=v_lang).pack(side="left", padx=(0, 14))

    # 1 ── backup copies
    f1 = tk.LabelFrame(body, text=" " + t("set_sec_backup") + " ", padx=10, pady=8)
    f1.pack(fill="x", pady=(0, 10))
    tk.Checkbutton(f1, text=t("set_backup_on"), variable=v_on, anchor="w").grid(
        row=0, column=0, columnspan=4, sticky="w")
    tk.Label(f1, text=t("set_backup_dir")).grid(row=1, column=0, sticky="w", pady=(6, 0))
    e_dir = tk.Entry(f1, textvariable=v_dir, width=46)
    e_dir.grid(row=1, column=1, sticky="we", pady=(6, 0))
    tk.Button(f1, text=t("set_browse"),
              command=lambda: _browse(v_dir, t("set_backup_dir"))).grid(
        row=1, column=2, padx=(6, 0), pady=(6, 0))
    tk.Button(f1, text=t("set_open_folder"),
              command=lambda: open_folder(v_dir.get().strip() or autosave.default_dir(base))).grid(
        row=1, column=3, padx=(6, 0), pady=(6, 0))
    tk.Label(f1, text=t("set_backup_dir_default").format(path=autosave.default_dir(base)),
             **note).grid(row=2, column=1, columnspan=3, sticky="w")
    row = tk.Frame(f1)
    row.grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 0))
    tk.Label(row, text=t("set_backup_every")).pack(side="left")
    tk.Entry(row, textvariable=v_min, width=5, justify="right").pack(side="left", padx=4)
    tk.Label(row, text=t("set_minutes")).pack(side="left", padx=(0, 18))
    tk.Label(row, text=t("set_backup_keep")).pack(side="left")
    tk.Entry(row, textvariable=v_keep, width=5, justify="right").pack(side="left", padx=4)
    tk.Label(row, text=t("set_copies")).pack(side="left")
    tk.Label(f1, text=t("set_backup_note"), **note).grid(
        row=4, column=0, columnspan=4, sticky="w", pady=(6, 0))

    # 2 ── start folders
    f2 = tk.LabelFrame(body, text=" " + t("set_sec_start") + " ", padx=10, pady=8)
    f2.pack(fill="x", pady=(0, 10))
    for r, (kind, lbl) in enumerate(START_KINDS):
        tk.Label(f2, text=t(lbl)).grid(row=r, column=0, sticky="w", pady=2)
        tk.Entry(f2, textvariable=v_start[kind], width=46).grid(row=r, column=1, sticky="we", pady=2)
        tk.Button(f2, text=t("set_browse"),
                  command=lambda v=v_start[kind], l=lbl: _browse(v, t(l))).grid(
            row=r, column=2, padx=(6, 0), pady=2)
        tk.Button(f2, text=t("set_clear"),
                  command=lambda v=v_start[kind]: v.set("")).grid(
            row=r, column=3, padx=(6, 0), pady=2)
    tk.Label(f2, text=t("set_start_note"), **note).grid(
        row=len(START_KINDS), column=0, columnspan=4, sticky="w", pady=(4, 0))

    # 3 ── hidden messages
    f3 = tk.LabelFrame(body, text=" " + t("set_sec_messages") + " ", padx=10, pady=8)
    f3.pack(fill="x", pady=(0, 10))
    lbl_done = tk.Label(f3, text="", fg="#0b6b1f")

    def _reset():
        if on_reset_messages:
            on_reset_messages()
        lbl_done.config(text=t("set_messages_done"))

    tk.Button(f3, text=t("set_messages_reset"), command=_reset).pack(side="left")
    def _whats_new():
        # The What's New window must get the clicks while it is open.
        if not on_whats_new:
            return
        win.grab_release()
        try:
            w = on_whats_new(win)
            if w is not None:
                win.wait_window(w)
        finally:
            if win.winfo_exists():
                win.grab_set()

    tk.Button(f3, text=t("set_whats_new"), command=_whats_new).pack(side="left", padx=(8, 0))
    lbl_done.pack(side="left", padx=(10, 0))

    # 4 ── problem files
    f4 = tk.LabelFrame(body, text=" " + t("set_sec_problems") + " ", padx=10, pady=8)
    f4.pack(fill="x")
    tk.Button(f4, text=t("set_open_log"), command=lambda: open_folder(base)).pack(side="left")
    tk.Label(f4, text=t("set_log_note"), **note).pack(side="left", padx=(10, 0))

    win.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - win.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - win.winfo_reqheight()) // 3
    win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    win.grab_set()
    win.focus_set()
    parent.wait_window(win)
    return res["value"]
