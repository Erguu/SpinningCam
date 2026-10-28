# -*- coding: utf-8 -*-
"""Questions before a big change (2026-10-28).

* ``ask_save``  - the program has unsaved changes and is about to be replaced
  or closed: Save / Don't save / Cancel.
* ``ask_model_change`` - a DIFFERENT mandrel model is about to be loaded: say
  plainly what happens (old -> new, how many operations get new passes, the
  blank radius), with the save question built in when there is something to
  save, so the operator sees ONE window, not two.

Plain buttons with real words (a messagebox only has Yes/No/Cancel). Natural
size (no fixed geometry), button bar packed bottom-first, so DPI scaling
cannot hide the buttons (project_dialog_sizing).
"""
import tkinter as tk

from i18n import t


def _ask(parent, title, head, lines, buttons, warn=""):
    """``buttons``: [(key, label, bold)], left to right. Returns a key, or None
    when the window is closed (= Cancel)."""
    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    res = {"value": None}

    def _close(key):
        res["value"] = key
        win.grab_release()
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", lambda: _close(None))
    win.bind("<Escape>", lambda _e: _close(None))

    bar = tk.Frame(win, padx=16, pady=12)
    bar.pack(side="bottom", fill="x")
    first = None
    for key, label, bold in reversed(buttons):
        b = tk.Button(bar, text=label, padx=10,
                      font=("Segoe UI", 9, "bold") if bold else ("Segoe UI", 9),
                      command=lambda k=key: _close(k))
        b.pack(side="right", padx=(6, 0))
        if bold:
            first = b

    body = tk.Frame(win, padx=20, pady=16)
    body.pack(side="top", fill="both", expand=True)
    tk.Label(body, text=head, justify="left", anchor="w", wraplength=520,
             font=("Segoe UI", 11, "bold")).pack(fill="x")
    for line in lines:
        tk.Label(body, text=line, justify="left", anchor="w", wraplength=520,
                 font=("Segoe UI", 10)).pack(fill="x", pady=(8, 0))
    if warn:
        tk.Label(body, text=warn, justify="left", anchor="w", wraplength=520,
                 fg="#c00000", font=("Segoe UI", 10, "bold")).pack(fill="x", pady=(12, 0))

    win.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - win.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - win.winfo_reqheight()) // 3
    win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    win.grab_set()
    (first or win).focus_set()
    parent.wait_window(win)
    return res["value"]


def ask_save(parent, name, why):
    """``why`` is what is about to happen ("open another program", ...).
    Returns "save", "discard" or None (cancel)."""
    return _ask(parent, t("uns_title"),
                t("uns_head").format(name=name),
                [t("uns_why").format(why=why)],
                [("save", t("uns_btn_save"), True),
                 ("discard", t("uns_btn_discard"), False),
                 (None, t("uns_btn_cancel"), False)])


def ask_model_change(parent, old, new, n_ops, blank_line, unsaved, name):
    """Returns "save" (save first, then load), "change" or None (cancel)."""
    lines = [t("mch_ops").format(n=n_ops)]
    if blank_line:
        lines.append(blank_line)
    lines.append(t("mch_stays"))
    lines.append(t("mch_backup"))
    if unsaved:
        buttons = [("save", t("mch_btn_save_change"), True),
                   ("change", t("mch_btn_change_nosave"), False),
                   (None, t("uns_btn_cancel"), False)]
        warn = t("mch_unsaved").format(name=name)
    else:
        buttons = [("change", t("mch_btn_change"), True),
                   (None, t("uns_btn_cancel"), False)]
        warn = ""
    return _ask(parent, t("mch_title"),
                t("mch_head").format(old=old, new=new), lines, buttons, warn)
