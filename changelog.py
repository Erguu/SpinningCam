"""User-facing changelog, shown once per new version on startup (see
``ui/dialogs/changelog_window.py``).

Keyed by version string. When you bump ``version.APP_VERSION``, add the matching entry
here with short, operator-facing bullet lines (what changed, not how it was coded).

An entry line is either:

* ``"plain string"`` — one bullet, rendered as it always was (versions up to 1.009);
* ``(title, detail, where)`` — preferred. ``title`` is a short bold headline (aim for
  one line), ``detail`` a sentence or two of grey text, ``where`` the click path to
  the thing (``"Program List ▸ right-click an operation ▸ Passes ▦"``). ``detail`` and
  ``where`` are optional, so ``(title,)`` and ``(title, detail)`` are valid.

One idea per line: prefer three short entries over one paragraph. Keep to BMP
characters (▸ ▦ ☑ are fine) — Tk 8.6 mishandles emoji such as 📍.
"""

CHANGELOG = {
    "1.044": [
        ("New: a long program can be split over several recipe slots",
         "Off by default. The PLC runs the slots one after another on the same part, "
         "with the spindle turning. Splits are only between passes or operations.",
         "Machine ▸ PLC ▸ Split a long program over several recipe slots"),
        ("You choose the first slot and how many slots to use",
         "Point reduction uses all chosen slots, so more slots keep more detail. "
         "Your choices are saved with the program.",
         "Export SCL (with the split option on)"),
        ("At a split the roller moves away from the part first",
         "A rapid move (10 mm X / 10 mm Z by default), only when the roller is still "
         "at the end of a pass. Never below 0.",
         "Machine ▸ PLC ▸ Retract at split X / Z"),
    ],
    "1.043": [
        ("Cut, Bend and Point can use the numbers the HMI shows",
         "Choose \"Machine zero (HMI)\" in \"Measured from\". Jog to the spot, read "
         "the HMI, type the same X and Z. They go to the machine unchanged.",
         "Program ▸ select a Cut, Bend or Point ▸ Measured from"),
        ("Switching \"Measured from\" keeps the same spot",
         "The numbers are converted for you. A grey line under the fields always "
         "shows the same spot in the other system.",),
        ("A Machine-zero position is fixed to the machine",
         "If you change the mandrel, the passes follow the new part but this "
         "operation stays where it is. Check it after a mandrel change.",),
        ("New: Spline Bow for spline passes",
         "Bends the P2→P3 part of a spline without moving P1, P2 or P3. "
         "Empty or 0 = the pass is unchanged. Bias sets where the fullest part is.",
         "Program ▸ select a spline pass ▸ Spline Bow (mm)"),
        ("New program icon",),
    ],
    "1.042": [
        ("A \"*\" in the title bar shows unsaved changes",
         "The title shows the program's name. A \"*\" after it means something "
         "is not saved yet. Camera, view switches and machine settings do not count.",
         "Title bar"),
        ("Save with Ctrl+S",
         "Saves to the program's own .ssp file. A program with no file yet asks "
         "for a name once. If a save fails, a message now says so.",
         "Project ▸ Save"),
        ("SoftSpinner asks before unsaved work is lost",
         "Before opening another program, loading a different model or closing: "
         "Save / Don't save / Cancel. Only when something is not saved.",
         "Project ▸ Open Project, Load Model, closing the window"),
        ("Changing the model shows what will happen first",
         "Old model → new model, how many operations get new passes, the blank "
         "radius, and that heights, reach and angles keep their mm values.",
         "Project ▸ Load Model (.STEP)"),
        ("Backup copies every 10 minutes, and before a model change",
         "Only when there are unsaved changes. They go to the autosave folder; "
         "your own .ssp is never changed by this. The newest 10 of each kind are kept.",
         "Settings ▸ Backup copies"),
        ("After a crash, the backup copy is offered at the next start",
         "It opens under the program's own name and keeps the \"*\" until you save.",),
        ("New Settings menu (next to View)",
         "Language, backup copies (on/off, folder, minutes, how many), start "
         "folders for the file windows, show hidden warnings again, What's New, "
         "open the log folder. These belong to this PC, never to a program.",
         "Settings"),
        ("The File menu is now called Project; Language moved into Settings",),
    ],
    "1.041": [
        ("Fixed: passes sometimes stayed on the old model after loading a new STEP",
         "If a model was loaded while the passes were still being calculated, "
         "some passes could stay on the old model, or the old result was shown "
         "over the new one. Loading now waits for that calculation and throws "
         "its result away.",
         "Process & Visual ▸ LOAD MODEL (.STEP)"),
        ("Loading a model shows a \"please wait\" window, then the result",
         "Nothing can be clicked while it loads. Afterwards a box says \"Model "
         "loaded\" with its height and base radius (check it is the right part), "
         "or \"Model NOT loaded\" and why. The loaded model's name is always "
         "shown in the title bar and at the bottom right.",
         "Process & Visual ▸ LOAD MODEL (.STEP)"),
        ("Blank radius: your value, or the suggested one",
         "Loading a model no longer changes the blank radius by itself. Type "
         "your real blank radius (Manual, kept in the program) or choose the "
         "suggested value. A line shows which value the passes were really "
         "calculated with. Older programs open with their own value, so their "
         "passes stay exactly the same.",
         "Process & Visual ▸ Blank radius (under LOAD MODEL)"),
        ("See the blank radius and reach a follow-blank row really used",
         "Rows with \"Reach follows blank\" now show the blank radius they were "
         "calculated for and the reach each pass got, straight from the "
         "calculation.",
         "Program List ▸ select a row ▸ under Reach"),
        ("Warning: follow-blank rows that use their manual reach",
         "When the blank is used up, such a row quietly uses its hidden manual "
         "Reach. The status bar and a warning now list these rows. Many older "
         "programs have them — they ran this way before too.",
         "Shown after Calculate"),
        ("Locked rows and a new model",
         "Loading a different model with locked rows asks first: move the "
         "locked passes onto the new mandrel and lock them again (settings and "
         "PLC tolerance stay as tested), unlock them, or cancel.",
         "Process & Visual ▸ LOAD MODEL (.STEP)"),
        ("Opening a program whose model is not on this PC",
         "Nothing is opened until you select the model: its name is shown and "
         "filled in. Cancel, or a model that cannot be read, leaves the program "
         "on screen as it was.",
         "Project ▸ Open Project"),
        ("Faster: the mandrel is measured only when it changes",
         "Changing the blank radius, Blank Z or the mandrel position no longer "
         "re-measures the mandrel (1-6 s each time), and loading a model "
         "measures it once instead of twice.",
         "Nothing to switch on"),
        ("\"Blank\" everywhere instead of \"sheet\"",),
    ],
    "1.040": [
        ("Lock a tested operation: it never changes again",
         "In PLC mode all passes share one line budget, so switching other "
         "operations off or on used to change the curves of the ones you had "
         "already tested. A locked operation always sends exactly the points "
         "and settings it had when you locked it, whatever else changes. The "
         "⚿ column shows locked rows; they are greyed out and cannot be edited, "
         "but you can still click them and read every value.",
         "Program List ▸ right-click an operation ▸ Lock"),
        ("⚠ = locked, but out of date",
         "If something it depends on changed (mandrel, tool, blank, an earlier "
         "operation), the row turns amber and the fields say why. Export still "
         "sends the locked passes, and asks you first.",
         "Program List ▸ ⚿ column"),
        ("Batch can change every field",
         "Not only numbers any more: on/off boxes and choices too (direction, "
         "pass shape, tool, retract order…), and Point operations. The fields "
         "ticked \"Batch\" in Customize View are listed first. Choosing a tool "
         "also sets each row's roller radius. Locked rows are never changed.",
         "Program List ▸ select rows ▸ right-click ▸ Batch…"),
        ("Change all selected operations at once",
         "Select several rows and switch on \"Change all selected\" above the "
         "fields. The field area gets an orange border, and a change you make "
         "is copied to every selected row that has that field — only the field "
         "you changed. One Ctrl+Z takes it all back. Off by default.",
         "Program List ▸ select several rows ▸ Change all selected"),
        ("Faster program list",
         "Editing a field or clicking a row is quicker on long programs (the "
         "list refresh went from 27 to 10 ms on a 172-row program).",
         "Nothing to switch on"),
    ],
    "1.039": [
        ("Fixed: the program crashed on start with reverse passes",
         "When a reverse pass was switched on and its passes were higher than "
         "the default mandrel (before the STEP file is loaded), the program "
         "closed with an error before its window appeared. It now starts "
         "normally.",
         "Nothing to switch on"),
        ("If the program cannot start, it offers to repair itself",
         "Instead of closing, it looks for the cause in its settings and asks, "
         "for example: \"The likely cause is these operations - switch them "
         "off?\" Nothing is deleted. If that is not enough it offers to reset "
         "the settings, keeping your operations (switched off). Your old "
         "settings are always saved first.",
         "Happens by itself when the program fails to start"),
        ("Put my old settings back",
         "Restores the settings saved before a repair. The program closes; open "
         "it again to use them.",
         "Help ▸ Put my old settings back…"),
    ],
    "1.038": [
        ("SCL Inspector shows exactly what the export writes",
         "With pass markers on, the inspector used to thin the passes less than "
         "the export really did, so the drawing looked finer than the file. Now "
         "the tolerance, line count and every line are the same as the exported "
         "file. With PLC mode off it only shows a note, because then the file "
         "keeps every point. It also follows the program by itself while open.",
         "Tools ▸ SCL Inspector"),
        ("See every move, not only the passes",
         "Rapids to the pass start, retracts, mandrel-end links, tool change and "
         "program end, and Point ops are drawn too. Each kind has its own "
         "checkbox. Mouse wheel zooms, dragging moves the view, a double-click "
         "zooms to a pass, and the ☑ column in the table hides single passes.",
         "Tools ▸ SCL Inspector"),
        ("Feed colours and full stops",
         "\"Colour by feed\" colours each line by its planned speed (slow = red, "
         "fast = cyan). \"Full stops\" marks every point where the machine stands "
         "still. Both have their own checkbox and are off to start with.",
         "Tools ▸ SCL Inspector ▸ Colour by feed / Full stops"),
        ("Find a line number from the machine screen",
         "Point at a dot to see its recipe line, command and feed. Type a line "
         "number in \"Go to line\" to jump straight to it.",
         "Tools ▸ SCL Inspector ▸ Go to line"),
        ("Open and compare .scl files",
         "Open a file that went to the machine instead of the current program, "
         "and lay a second file over it in light grey. Both files follow the same "
         "checkboxes and hidden passes.",
         "Tools ▸ SCL Inspector ▸ Open .scl file… / Compare with .scl…"),
        ("On/Off works on all selected operations",
         "With several operations selected, On/Off used to switch only one of "
         "them. Now it switches them all: if any is on, all go off; if all are "
         "off, all go on.",
         "Program List ▸ select several ▸ right-click ▸ On/Off"),
    ],
    "1.037": [
        ("Fixed: passes disappeared and the STEP was asked for every start",
         "On a machine with the roller on the minus-X side, a Linear (full) "
         "operation with a back pass stopped the whole calculation. No passes "
         "were drawn, and at start-up the program asked for the STEP file again "
         "even though it was there. This now calculates normally.",
         "Nothing to switch on; open the program again"),
        ("Stop short (mm): end the stroke toward the mandrel early",
         "On a back pass or a reverse pass, the stroke that travels TOWARD the "
         "mandrel now stops this many millimetres early, measured along the path. "
         "Leave it at 0 and nothing changes.",
         "Program List ▸ an operation with a back pass or reverse ▸ Stop short (mm)"),
        ("Start from last: begin where the previous stroke stopped",
         "Tick this and the first pass of the operation starts at the point "
         "closest to where the roller stopped before, instead of at the mandrel. "
         "The program moves the pass along the wall by itself so the two meet; "
         "the move is shown at the top of the pass information. Off to start "
         "with.",
         "Program List ▸ an operation ▸ Start from last"),
        ("Exit Max Points now also works on back passes",
         "Before, the point limit was ignored on back passes, so they kept many "
         "more points than asked. Programs without a limit are unchanged.",
         "Program List ▸ an operation ▸ Exit Max Points"),
    ],
    "1.036": [
        ("Moves that go nowhere are no longer written",
         "A program sometimes carried a fast move to the exact point the roller "
         "was already standing on. It moved nothing, but the machine still had to "
         "accept it, start it and report it done, and it used up one of the 1000 "
         "lines a recipe can hold. Those lines are now left out. Only fast moves "
         "are affected, and only when every axis named on the line is already "
         "there — a cutting move is never removed, and neither is a move of even "
         "a hundredth of a millimetre.",
         "Nothing to switch on; it applies to every saved program and recipe"),
    ],
    "1.035": [
        ("See where the machine really stops",
         "With continuous-motion export on, the 3D view now puts a black dot on "
         "every point where the machine actually stops. A long stretch of a pass "
         "with no dots runs without stopping. The dots are worked out from the "
         "same recipe the export writes, so they always match the file. Switch "
         "them off under the rapid-moves tickbox.",
         "Process ▸ Show Stops (continuous motion)"),
        ("No end retract: no lift at the mandrel end",
         "A reverse pass, and a back pass, end where the next pass begins — yet "
         "the roller still retracted and came straight back, which costs two "
         "stops and an air move. Tick this on that operation and the retract is "
         "replaced by a short slow move to the next start, or by nothing at all "
         "when it is the same point. It is OFF to start with, and it refuses "
         "itself whenever something needs the roller clear: a tool change, a "
         "spindle or feed change, a Point operation, a command on that pass, a "
         "start further away than the limit, or a move that would pass closer to "
         "the part than its own ends. The last pass of the program always "
         "retracts.",
         "Program List ▸ a reverse operation or one with a back pass ▸ No end retract (under Retract X / Z)"),
        ("Corners are planned on both sides now",
         "Continuous motion used to slow only the line going INTO a corner. After "
         "a turn the machine keeps drifting for a moment while it already runs the "
         "next line, so the line coming OUT of the corner is now slowed the same "
         "way. This is what the machine's fault last time came from. Sharp corners "
         "that stop exactly are unaffected.",
         "Machine Settings ▸ PLC Output Mode ▸ Continuous-motion export"),
        ("Two settings were corrected",
         "\"PLC scan time T\" is now called \"Drive smoothing T\" — the number is "
         "the same, but it means how long the drive takes to change speed after a "
         "corner, which is what the corner feed is planned from. And the exact-stop "
         "angle now stops at 90 degrees: above that the machine faults instead of "
         "blending. Keep the feed override at 100% while continuous motion is on.",
         "Machine Settings ▸ PLC Output Mode"),
        ("Clearer advice about line length",
         "Before saving a continuous-motion program, the warning now uses plain "
         "words and says exactly which setting to change, from what to what. It "
         "also warns about the opposite problem: a curve cut into lines that are "
         "too long, which slows the machine and cuts inside the curve. About "
         "2.5 mm per line is best on curves.",
         "Machine Settings ▸ PLC Output Mode ▸ Continuous-motion export ▸ Export SCL"),
    ],
    "1.034": [
        ("New option: continuous-motion export (experimental)",
         "For the experimental PLC that can move from one line to the next "
         "without stopping. Cutting lines are marked so the machine keeps "
         "moving; sharp corners and Point operations still stop exactly, and "
         "the feed is lowered before smaller corners. It is OFF to start with. "
         "With it off, the PLC file is exactly the same as before.",
         "Machine Settings ▸ PLC Output Mode ▸ Continuous-motion export"),
        ("Only load these files on the experimental PLC",
         "The normal production PLC does not know these lines and would skip "
         "them, jumping straight between the remaining points. The file header "
         "and the export message both warn you when the option is on."),
        ("Warning about lines that are too short",
         "With continuous motion on, before saving the program tells you which "
         "operations have lines too short for smooth motion, and suggests "
         "values for P2 Max Points / Exit Max Points (current → suggested). "
         "It only advises; nothing changes unless you type the new value.",
         "Machine Settings ▸ PLC Output Mode ▸ Continuous-motion export ▸ Export SCL"),
        ("Fixed: an open pass table now shows edits made to its operation",
         "If you changed a value on the operation while its pass table was "
         "open, the table kept showing the old number until you pressed "
         "Refresh. It now updates straight away.",
         "Program List ▸ right-click an operation ▸ Passes ▦"),
    ],
    "1.033": [
        ("One pass, one number",
         "If an operation has only one pass, that pass IS the operation — so "
         "there is no longer a separate pass value to disagree with it. What "
         "you type in the pass table goes straight into the operation's own "
         "fields: Clearance, Extend, Angle, Reach and Zone Start Z. This fixes "
         "the case where an operation said Clearance 1.0 while the pass table "
         "said 0.5, the machine ran 0.5, and there was no way to tell which "
         "number was real.",
         "Program List ▸ right-click an operation ▸ Passes ▦"),
        ("Values already sitting on a single pass are moved up for you",
         "Opening the pass table on such an operation moves them into the "
         "operation and tells you how many moved. THE TOOLPATH DOES NOT "
         "CHANGE: the value that moves is the one the machine was already "
         "using, so your existing programs run exactly as before — only the "
         "second, disagreeing number disappears. Ctrl+Z puts it back.",
         "Program List ▸ right-click an operation ▸ Passes ▦"),
        ("You can switch this off per operation",
         "There is a \"1 pass = op values\" tickbox under Pass Count, on "
         "every roughing operation set to 1 pass. It is on to start with. "
         "Untick it on an operation where you really do want to keep a "
         "separate value for the pass — the other operations are not "
         "affected.",
         "Program List ▸ select a 1-pass operation ▸ 1 pass = op values"),
        ("Two values are deliberately left on the pass",
         "Moving them really would change the cut, so they stay put and the "
         "line under the table says why. Reach stays when \"follow blank "
         "sheet\" is on for that operation, because the pass value beats "
         "follow mode and the operation's Reach does not. Angle stays when "
         "the operation is in raw X/Z mode with Pass Angle empty, where an "
         "angle value does nothing anyway.",
         "Program List ▸ right-click an operation ▸ Passes ▦"),
    ],
    "1.032": [
        ("Send a problem to the developers in one step",
         "When something looks wrong, this collects everything needed to "
         "reproduce it into a single .zip: the program on screen (including "
         "edits you have not saved), the log files, your settings, your machine "
         "profile, the tool library and the G-code that would go to the "
         "machine. You tick what to include, save the file, and send it "
         "however you normally contact us. Nothing is sent automatically and no "
         "internet connection is needed, so it works behind the factory "
         "firewall. Every line shows its size and has a Preview button, so you "
         "can read any file before you send it. Your licence file is never "
         "included.",
         "Help ▸ Send Report to Devs…"),
        ("Write one sentence about what went wrong",
         "The box at the top of that window matters more than any of the "
         "files. We can read every number in your program, but only you can say "
         "which pass looked wrong or what you expected instead. A report with "
         "no description usually costs a full extra day of questions back and "
         "forth. Best moment to send one is right after the problem happens, "
         "before you close the program.",
         "Help ▸ Send Report to Devs…"),
        ("The log from your previous session is kept now",
         "The log file used to be wiped every time the program started. That "
         "meant if you hit a fault, closed the program and opened it again to "
         "report it, the record of the fault was already gone. One session back "
         "is now kept, and a report picks up both."),
        ("Fixed: the \"Conformal Clr\" box could show the wrong state",
         "The box has three states — on, off, and not set (follow the global "
         "\"Conformal Path - Rough\" setting) — but a checkbox can only show "
         "two. With the global switched on, an operation you had never touched "
         "was running conformal while its box looked empty, and the pass "
         "diagram drew the non-conformal shape. The picture disagreed with the "
         "machine. An operation that follows the global now shows a grey "
         "\"(from global setting)\" note beside the box, which disappears once "
         "you set it yourself.",
         "Program List ▸ select an operation ▸ Conformal Clr"),
        ("Worth re-checking if you ever ticked that box on and off",
         "Doing that wrote an explicit \"off\" onto the operation, and an "
         "explicit off overrides the global setting. The pass then moved from "
         "surface-normal placement to purely radial placement on any sloped "
         "wall — and looked identical before and after. If you have operations "
         "where you experimented with that box, open them and confirm the value "
         "is what you intended. Toolpaths are otherwise unchanged by this "
         "release: only what the screen reports was wrong.",
         "Program List ▸ select an operation ▸ Conformal Clr"),
    ],
    "1.031": [
        ("The operator can see which pass is running",
         "The machine screen could only say \"Line 47 of 99\", which tells the "
         "person standing at it nothing — the job is described in passes. Tick "
         "this box and the recipe carries the operation and pass numbers too, so "
         "the screen reads \"Op 2 of 5, Pass 3 of 10\". Most useful while proving "
         "out a new part, which is exactly when someone is watching.",
         "Machine tab ▸ PLC ▸ Emit pass markers"),
        ("It costs recipe lines, so it is your choice per program",
         "One line per operation and one per pass — about 19 on a short program, "
         "32 on a long one. On a program near the machine's 1000-line limit that "
         "has to come out of the toolpath. Auto-tune already allows for it: the "
         "marker lines are set aside before the tolerance is chosen, so a program "
         "that fits still fits. Leave the box off for production programs where "
         "you want every line spent on the path.",
         "Machine tab ▸ PLC ▸ Emit pass markers"),
        ("Nothing changes unless you tick the box",
         "With it off the exported recipe is identical to before, and a recipe "
         "without markers runs on the machine exactly as it does today. The "
         "numbers shown are the ones already written in the file: an operation "
         "keeps its row number from the list even if a row above it is switched "
         "off, and a return pass carries the number of the pass it returns from.",
         "Machine tab ▸ PLC"),
    ],
    "1.030": [
        ("You can hide the rapid (G0) lines",
         "The orange dashed lines showing the roller travelling between passes "
         "can now be switched off. On a program with many passes they cover the "
         "cutting paths you are actually trying to look at. The roller's line to "
         "the first pass goes with them. Hiding is a VIEW change only — the "
         "moves still happen, and the G-code and recipe are untouched.",
         "Process tab ▸ Show Rapid (G0) Moves"),
        ("\"Draw at roller tip\" now moves everything, not just the passes",
         "It used to move only the cutting lines, leaving the rapid moves and "
         "the Point triangles at the roller centre — so the rapids no longer met "
         "the passes they connect, and a Point sat a tool-radius away from the "
         "lines you were reading it against. All three now move together. A "
         "Point measured from the mandrel surface lands exactly on the sheet, "
         "which makes it easy to check at a glance.",
         "Process tab ▸ Draw passes at roller tip"),
        ("Your view settings stay yours when you open someone's program",
         "A saved program carries every setting, including how the 3D view was "
         "set up the day it was saved. Opening a colleague's file could "
         "therefore hide your rapid lines or shift every drawn path, with "
         "nothing on screen saying why. These two view switches are now kept as "
         "you have them, the same way your pass colours already were.",
         "File ▸ Open"),
    ],
    "1.029": [
        ("A Point can follow the part, like a pass does",
         "You give a pass its Zone Start Z and the software works the X out from "
         "the mandrel — so passes move when the mandrel or the sheet thickness "
         "changes. A Point used to be a fixed pair of numbers that never moved. "
         "It now has a \"Measured from\" setting: pick \"The mandrel surface\" and "
         "you type only the Z plus a standoff, and the X follows the part exactly "
         "as a pass would. Standoff 0 sits touching the sheet; the tool radius and "
         "sheet thickness are already counted.",
         "Program List ▸ select a Point ▸ Measured from"),
        ("...or from the previous pass, or from Program Start",
         "Two more choices, both an offset you type as ΔX / ΔZ. \"End of previous "
         "pass\" measures from where that pass finished cutting. \"Program Start\" "
         "measures from the machine's home point — handy for a park position that "
         "should follow the home setting. ΔX keeps the sign you type: +20 always "
         "raises X, whichever side the roller is on.",
         "Program List ▸ select a Point ▸ Measured from"),
        ("Nothing moves unless you ask it to",
         "\"Fixed position\" is still the default and is exactly the old "
         "behaviour, so every Point you have already placed stays where it is. "
         "When you do use the mandrel surface, the resolved X is printed under "
         "the field so you can check it against the DRO — and if the Z falls off "
         "the end of the mandrel you get a warning, because the radius reading is "
         "clamped there and the X would not be the number you meant.",
         "Program List ▸ select a Point"),
    ],
    "1.028": [
        ("The retract can move one axis at a time",
         "After a pass the roller pulls away from the work. That has always been "
         "one diagonal move; now every operation can choose \"X first, then Z\" "
         "or \"Z first, then X\" instead. Nothing changes unless you ask for it — "
         "the setting starts on \"Both together\", which is exactly the move your "
         "existing programs already make.",
         "Program List ▸ select an operation ▸ Retract order"),
        ("Z first can scratch the part, and the program says so",
         "The retract begins with the roller still ON the work. Moving Z first "
         "drags it along the surface for the whole Z distance before lifting it "
         "clear; X first lifts away and then travels. Choosing Z first shows a "
         "standing warning next to the setting and a note in the status bar "
         "after calculating, so it still reaches you if the setting came in with "
         "an opened program. It is a warning, not a block — if you have measured "
         "your setup and want it, you can have it.",
         "Program List ▸ select an operation ▸ Retract order"),
        ("Splitting the retract costs one recipe line per pass",
         "Worth knowing before you turn it on across a long program: a split "
         "retract writes two machine lines instead of one. With 250 passes that "
         "is 250 extra lines against the machine's 1000-line limit. The capacity "
         "figure in the SCL export dialog shows where you stand.",
         "Export ▸ SCL"),
    ],
    "1.027": [
        ("New operation: Point — just go to a position",
         "Until now the axes only moved as a side effect of making a pass, so "
         "there was no way to say \"put the roller here\" without inventing a "
         "pass around it. A Point operation does only that: you type an X and a "
         "Z and the machine goes there. Use it to park the roller, to clear a "
         "fixture, or to change the tool at a place you choose rather than "
         "wherever the last pass happened to end — give the Point a different "
         "tool and the change happens there. Point X is the MACHINE X you read "
         "on the DRO, the same as the cutting and bending fields.",
         "Program List ▸ + Add ▾ ▸ Point"),
        ("You can move one axis at a time instead of both together",
         "A Point can travel both axes at once (one diagonal move, the "
         "default), or X all the way and then Z, or Z and then X. Splitting the "
         "move costs one extra line in the machine recipe, which is worth "
         "knowing on a long program against the 1000-line limit.",
         "Program List ▸ select a Point ▸ Axis order"),
        ("A Point goes at rapid speed, or at your feed if you prefer",
         "Rapid (G0) is the default, because that is what \"go there\" usually "
         "means. Untick it and the move runs at the operation's Feed instead — "
         "for easing into a fixture rather than arriving at full speed.",
         "Program List ▸ select a Point ▸ Rapid (G0)"),
        ("Point positions show as grey triangles in the 3D view",
         "A Point draws no toolpath, so without a marker the roller would just "
         "appear somewhere new between two passes with nothing to explain why. "
         "A Point has no Retract field on purpose: a retract runs after the "
         "move and would immediately undo the position you just asked for — to "
         "leave a point in a controlled way, add a second Point.",
         "3D view"),
    ],
    "1.026": [
        ("The suggested blank was about 20% too small",
         "Suggest ✨ worked out the blank from the profile's SMALLEST radius as "
         "if that were the closed bottom, while the sheet-edge rings worked it "
         "out from the radius at the base — the same claim, two different "
         "answers. The base is the closed bottom, so the rings were right and "
         "the suggestion was wrong: about 17% short across the diameter, 30% "
         "short in area, and the flange model said that blank ran out halfway "
         "up the mandrel. SUGGESTED BLANKS ARE NOW LARGER. The spinnability "
         "warning may come up more often as a result — that is correct, the "
         "sheet really is that big. Programs you have already made are "
         "untouched; the blank size is saved with the program and Suggest only "
         "offers a number.",
         "Program List ▸ Suggest ✨"),
        ("Follow-the-sheet-edge now measures the real stroke",
         "When a pass is set to follow the blank edge, the reach it needs is "
         "measured along the slanted stroke the roller actually travels, not as "
         "a flat radial distance. A multiplier of 1.0 now genuinely lands on the "
         "sheet edge instead of stopping short of it.",
         "Program List ▸ select an operation ▸ Follow Blank Edge"),
        ("The 3D view can show where the sheet edge is predicted to be",
         "Rings mark the estimated free edge of the sheet at each pass, so you "
         "can see how much material is still hanging out before you commit. It "
         "is a prediction for the eye only — it does not change a single "
         "coordinate. A pass with no flange left draws no ring rather than a "
         "ring lying on the mandrel, which used to read as \"the edge is here\".",
         "Process tab ▸ Show Predicted Sheet Edge"),
    ],
    "1.025": [
        ("Compare two passes side by side",
         "When one pass behaves differently from another and you cannot see "
         "why, put the two next to each other. Pick any two passes — they may "
         "be in different operations, and one may be a reverse pass. The table "
         "lists everything about both and marks every row that DIFFERS, so the "
         "one setting nobody remembers changing stops hiding among the fifty "
         "that match. \"Only differences\" hides the rest. Each side is picked "
         "in two steps — choose the operation, then the pass inside it — so the "
         "list you scan stays short however long the program gets.",
         "Program List ▸ Compare ⇄  (also on the right-click menu)"),
        ("It shows where each number came from, not just the number",
         "Two passes can show the same Reach for completely different reasons — "
         "one from the operation's own field, the other from the progressive "
         "fan, the blank-edge follow, or a value pinned by hand on that one "
         "pass. Each value now carries that tag, and a field the operation "
         "never set is shown as the value the machine will really use, marked "
         "\"default\", so an unset field and a field set to the same number are "
         "not reported as a difference.",
         "Program List ▸ Compare ⇄ ▸ click any row"),
        ("You can change values straight from the comparison",
         "Double-click a value to edit it, on either side. For the five "
         "per-pass values (P1_Z, Extend, Clearance, Angle, Reach on roughing) "
         "you are asked whether you mean THIS PASS ONLY or the WHOLE "
         "operation; every other setting can only apply to the whole "
         "operation, and it says so — naming the operation and how many passes "
         "that is — before anything is staged. Edits wait until [Apply], which "
         "writes them all as one undo step.",
         "Program List ▸ Compare ⇄ ▸ double-click a value"),
        ("Copies are numbered instead of collecting \"(copy)\"",
         "Duplicating \"Rough\" now gives \"Rough 2\", then \"Rough 3\" — a "
         "copy of a copy no longer reads \"Rough (copy) (copy) (copy)\". A name "
         "that already ends in a number carries on from it, and the number "
         "skips anything already in use. Names you have already saved are left "
         "exactly as they are; only new copies are named the new way.",
         "Program List ▸ right-click an operation ▸ Copy"),
    ],
    "1.024": [
        ("Speed Mode is now RPM only",
         "CSS (constant surface speed) has been switched off. The machine's "
         "recipe has no constant-surface-speed mode — it carries a fixed RPM — "
         "so a surface speed in m/min was being sent to the machine as if it "
         "were RPM: ask for 200 m/min and the spindle ran 200 RPM, with nothing "
         "on screen saying so. NOTHING YOUR MACHINE DOES HAS CHANGED. Older "
         "operations saved as CSS keep their number and now show it as RPM, "
         "which is what they have always run.",
         "Program List ▸ select an operation ▸ Speed Mode"),
        ("Tool changes no longer stop the spindle",
         "The turret now indexes with the part still turning, and the new "
         "operation's speed is set just before the change so the spindle is up "
         "to speed when the first cut starts. Before, every tool change stopped "
         "the spindle and restarted it — a spin-down and a spin-up each time, "
         "for nothing. The roller still retracts to the tool-change point first; "
         "that clearance is unchanged.",
         "Program List ▸ operations using different tools"),
        ("Shorter recipes: the spindle is only commanded when the speed changes",
         "An operation that runs at the same speed as the one before it no "
         "longer repeats the command — the spindle is already turning at that "
         "speed, so the line did nothing but use up part of the machine's "
         "1000-line limit. One real program spent 25 of its 205 lines this way; "
         "another spent 15 while sitting one line under the limit. Every real "
         "speed change is still commanded.",
         "Export ▸ SCL for TIA Portal"),
        ("Pass colours: reverse passes finally look different",
         "A reverse pass used to be drawn in exactly the same colour as a "
         "forward one, so the thing you most need to spot in the 3D view was "
         "invisible. Reverse now has its own colour, and cutting and bending "
         "have theirs instead of sharing the roughing blue. You can change any "
         "of the six colours yourself, and the same colours tint the rows of "
         "the operation list so the list and the 3D view always agree. Colours "
         "are yours, not the part's: opening someone else's program will not "
         "repaint your screen.",
         "Process tab ▸ Pass Colors"),
        ("Warning when an operation has zero spindle speed",
         "An operation with Speed set to 0 tells the machine to run that whole "
         "pass with the part standing still — found on a real recipe, on two "
         "cuts and a bend. Exporting now lists those operations and asks "
         "whether to carry on. It is a warning, not a block. Clearing the Speed "
         "box does NOT give you zero; it falls back to the general speed "
         "setting.",
         "Export ▸ G-code or SCL"),
    ],
    "1.023": [
        ("Deleting every operation now really does empty the program",
         "If you cleared the operation list, the program did not go with it: "
         "the toolpath quietly rebuilt itself from an old setting that is not "
         "shown anywhere in this version, and an export could still hand the "
         "machine a full roughing program — on one real recipe, twelve passes "
         "and over a thousand lines of motion. An empty operation list now "
         "means exactly that: no passes, and nothing to export. Programs that "
         "have operations are completely unaffected.",
         "Program List ▸ select operations ▸ Delete"),
        ("Reverse operations with the Back Pass tick show the right pass numbers",
         "Since the last version a reverse operation no longer builds a back "
         "pass, because it already is the return stroke — but the screen had "
         "not been told. If the tick was still set, the 3D view counted a pass "
         "that does not exist, so the colours, the pass navigator, the roller "
         "size shown per pass and the operation sheet all pointed one pass "
         "further along than the machine was actually running. They agree "
         "again. WHAT THE MACHINE CUT WAS ALWAYS CORRECT — the G-code and the "
         "recipe never used that count, so no exported program was ever wrong.",
         "Program List ▸ select a reverse operation ▸ Back Pass"),
        ("Break points can now be deleted on older operations",
         "On an operation whose bend came from the older single break point, "
         "opening the break-point editor, deleting every row and pressing OK "
         "did nothing — the bend came straight back, however many times you "
         "tried. Emptying the table now means what it says. Only the pass you "
         "edit is affected; the other passes keep their bend, and removing that "
         "pass's edit brings the old one back if you want it. Operations you "
         "have not touched cut exactly as before.",
         "Program List ▸ right-click an operation ▸ Passes ▦ ▸ Break points…"),
        ("The recipe database layout no longer asks on every export",
         "It describes your PLC's data block, not the program, so the answer "
         "was the same every time. It is now set once from Machine ▸ PLC ▸ "
         "\"Recipe DB layout…\", where the current setting is shown next to the "
         "button, and it is saved with the machine. You can open it with no "
         "program loaded, which is useful when setting a machine up. The export "
         "still stops and asks in the one case that matters: when the saved "
         "size is too small for the recipe being written, because growing it "
         "adds arrays your PLC's loader was not built for.",
         "Machine ▸ PLC ▸ Recipe DB layout…"),
        ("The SCL export no longer looks like it has frozen",
         "With Auto-tune ticked, exporting a recipe sat with the window "
         "unresponsive while it searched for the right tolerance — long enough "
         "on a big program to look like a crash. It now takes about a tenth of "
         "the time. IT FINDS EXACTLY THE SAME ANSWER: the same tolerance, the "
         "same line count, the same clearance. Nothing about the exported "
         "recipe changes, it just stops making you wait for it.",
         "Machine ▸ PLC ▸ Auto-tune tolerance, then File ▸ Export ▸ SCL"),
    ],
    "1.022": [
        ("Break points now work on reverse passes too",
         "They behave exactly as they do on a forward pass, with nothing to "
         "switch on first. Two things are worth knowing. The percentage is a "
         "PLACE ON THE PART, not a moment in the stroke: 0 % sits at the "
         "mandrel and 100 % at the far end of the leg in both directions, so a "
         "reverse pass simply reaches your 40 % bend near the END of its "
         "travel and cuts the same shape. And because breaks move the free end "
         "of the leg, on a reverse pass they move where the roller FIRST "
         "touches down — check the approach before you run it.",
         "Program List ▸ right-click an operation ▸ Passes ▦ ▸ Break points…"),
        ("A reverse pass is now simply the forward pass driven backwards",
         "Until now it ignored every exit shape: you could set an Exit Bow or "
         "an Exit Arc Angle on a reverse operation and the machine still cut a "
         "straight leg. That is fixed — exit arc, exit bow, the curl and break "
         "points all do the same job in both directions. IF YOU HAVE A REVERSE "
         "OPERATION WITH ONE OF THOSE FIELDS SET, SAVED BEFORE THIS VERSION, "
         "IT NOW CUTS THAT SHAPE. \"Why is my pass odd?\" lists every operation "
         "affected, by name. Reverse passes with no exit shape set are "
         "unchanged.",
         "Help ▸ Why is my pass odd?"),
        ("Exit Max Points now works on reverse passes as well",
         "The cap that limits how many recipe lines the exit leg may use was "
         "silently doing nothing on a reverse pass — you set it and the line "
         "count did not move. It now trims a reverse pass exactly as it trims "
         "a forward one, including the warning you get before an SCL export "
         "when a tight cap flattens a break you drew. The same applies to the "
         "P2 Radius point cap.",
         "Program List ▸ select an operation ▸ Path Shape ▸ Exit Max Points"),
        ("A reverse operation no longer builds a back pass",
         "A back pass is the return half of a forward pass, run without "
         "stopping — so a reverse pass already is one. The tick used to "
         "produce a second stroke that retraced the positioning arm and, on a "
         "tapered mandrel, sat about 15 mm clear of the part doing no work. It "
         "is not built any more, and the audit tells you where the tick is "
         "still set.",
         "Program List ▸ select an operation ▸ Back Pass"),
        ("Reverse passes are drawn correctly in the 3D view",
         "The straight arm between the contact point and the start of a "
         "reverse pass was drawn with a bow of several millimetres that the "
         "toolpath never had — which is why the 3D view and the SCL Inspector "
         "disagreed. The Inspector was right. Only the picture changed; no "
         "toolpath, G-code or recipe moves.",
         "3D view"),
    ],
    "1.021": [
        ("Break points: bend the exit where you want, as many times as you want",
         "The old \"Exit Mid Rotation\" allowed ONE bend and lived on the "
         "operation. It is replaced by a per-pass list: each row says \"at 40 % "
         "along the exit, bend the rest by −12°\". Angles are relative, so two "
         "rows of 10° turn the tail 20° in total. Programs that still carry the "
         "old single rotation run EXACTLY as before — the window opens showing "
         "that bend, and it stays on the operation until you press OK.",
         "Program List ▸ right-click an operation ▸ Passes ▦ ▸ Break points…"),
        ("Set the breaks on every pass at once, and ramp the angle if you want",
         "Apply to this pass or to all of them. With all passes you can also "
         "ramp: each row walks from its angle on the first pass to the \"angle "
         "at last pass\" value on the last one, in equal steps — the same idea "
         "as Progressive in the Pass Table. Leave the last column empty to keep "
         "a row constant. Any single pass can still be adjusted afterwards.",
         "…▸ Break points… ▸ Apply to"),
        ("You are told when the point cap flattens a break you drew",
         "Exit Max Points spaces the surviving points evenly and cannot tell a "
         "break from ordinary filler — and because a flattened break moves the "
         "tool AWAY from the part, the clearance check that guards the cap sees "
         "nothing wrong. It used to happen in silence. Before an SCL export you "
         "now get told which passes lost bend and how much, and the fix is "
         "spelled out: raise Exit Max Points to at least (breaks + 2).",
         "File ▸ Export SCL for TIA Portal (.scl)"),
        ("The 2D sketches now agree with the 3D view — and with each other",
         "The Pass Table, the waypoint editor and the SCL Inspector each drew a "
         "pass a different way up: two of them had the axes swapped, and only "
         "one mirrored the picture for a machine with the roller on the negative "
         "side. All three now take their orientation from wherever you have the "
         "3D view pointed, and say which way they drew it. The layout is fixed "
         "while a window is open, so a sketch never turns under your hands.",
         "Program List ▸ … ▸ Passes ▦ · Tools ▸ SCL Inspector"),
        ("Windows open big enough to show their own buttons",
         "On a screen set to 125 % or 150 %, text and buttons grow but the "
         "windows were still asking for a fixed size — so the bottom row, the "
         "one with OK and Cancel, could end up cut off, and the only cure was to "
         "drag the window bigger. Every window now opens as large as its "
         "contents need, and cannot be shrunk small enough to hide its buttons. "
         "On a genuinely small screen the table shrinks instead of the buttons.",
         "All windows"),
    ],
    "1.020": [
        ("You can now draw the exit tail yourself, point by point",
         "The part of a pass after the roller leaves the mandrel used to be described "
         "only by numbers — reach, angle, bow. Now you can place the points it runs "
         "through. The editor opens already filled with the tail the pass runs today, "
         "so you start from a shape that works and nudge it; a point that would put "
         "the roller inside its clearance is refused on the spot, with the reason. "
         "The last point ends the pass, so reach and pass angle are greyed out while "
         "a tail is drawn. Each point can carry its own feed. Passes with no drawn "
         "tail behave exactly as before.",
         "Program List ▸ right-click an operation ▸ Passes ▦ ▸ Exit tail…"),
        ("A drawn tail runs exactly as drawn — five points cost five lines",
         "The points are joined by straight lines by default, which is what this "
         "machine wants: it cannot blend corners and a recipe cannot exceed 1000 "
         "lines. A smooth curve through the same points is still available per pass, "
         "but it turns five points into about a hundred, so it is off unless you ask "
         "for it.",
         "…▸ Exit tail… ▸ Shape"),
        ("The program now tells you when a tail you drew is not running",
         "Reverse passes, back passes and spline-shaped passes build their exit "
         "differently and ignore drawn tails. They used to ignore them silently — the "
         "points stayed in the file and the pass table showed a shape the machine "
         "would never cut. The button now says why it is unavailable, and the pass "
         "table no longer shows a tail that is not being run.",
         "Program List ▸ right-click an operation ▸ Passes ▦"),
        ("You can cap how many points the P2 corner and the exit leg spend",
         "Both are the smoothest parts of a pass and the most expensive in recipe "
         "lines. Each operation can now cap its own — leave them empty and nothing "
         "changes. Set a cap and the shape is kept, drawn with fewer points, freeing "
         "lines for the rest of the program. If a cap is too tight to hold the shape "
         "it is refused rather than quietly ignored, and the reason is shown.",
         "Program List ▸ select an operation ▸ Path Shape ▸ P2 Max Points / Exit Max Points"),
    ],
    "1.019": [
        ("The recipe no longer begins by pulling the roller back to zero — re-export",
         "An exported recipe used to open with two identical rapids to the zero "
         "position. The machine homes before every run, so at best they did nothing; "
         "but if you had jogged in, or the start cylinder had moved the roller, those "
         "two lines dragged it back to zero before the job began. They are no longer "
         "written into a PLC recipe. Ordinary .nc output is unchanged. Recipes are now "
         "two lines shorter and the header checksum has changed, so export yours "
         "again — a recipe already sitting in the PLC keeps its old checksum and "
         "still runs.",
         "File ▸ Export SCL for TIA Portal (.scl)"),
        ("The tool list now shows Rr, and marks tools that were never calibrated",
         "Rr — the calibrated reach the toolpath actually uses — only appeared in the "
         "editor at the bottom, so you had to click each tool to see it. It is now a "
         "column. A tool with no calibrated Rr reads \"⚠ <number> (uncalibrated)\", "
         "where the number is the disc Radius the path falls back to instead, so you "
         "can see the value in use. Nothing is blocked and no tool behaves "
         "differently. Worth knowing: an uncalibrated tool also skips the "
         "Rr-must-not-be-below-Radius gouge check, which can only run once Rr is set.",
         "Tools ▸ Tool Library..."),
        ("The Machine tab's \"Custom Commands\" table is now called \"Adding M code\"",
         "Same table, same rows, nothing about your machine or your programs changes. "
         "The old title did not read as \"this is where I add my M-codes\", which is "
         "what the table is actually for. The places that point you at it — the "
         "export warning, the back-support cylinder note and the M-code help — now "
         "call it by the new name too.",
         "Machine ▸ Adding M code"),
        ("The black strip across the top is gone",
         "It showed the program name and the version — both of which the window's "
         "own title bar already shows, and the version appears in the sidebar as "
         "well. Three places for the same two facts, costing a strip of height on "
         "every screen. Removed; you get that height back for the 3D view. Nothing "
         "else moves.",
         "Main window"),
        ("The program is now called SoftSpinner",
         "The name shown in the title bar, the header strip, the startup machine/licence "
         "window, the About box and the user guide drops the EMS prefix — the product "
         "name on its own. Licence messages that used to say \"contact EMS\" now say "
         "\"contact your supplier\", which stays correct whoever you got it from. "
         "Nothing about how the program works has changed.",
         "Title bar · Help ▸ About"),
        ("The About box was showing the wrong version number",
         "It read V1.002 no matter which version you were running — the number was "
         "written into the text instead of being read from the build. It now matches "
         "the title bar. Nothing else changes.",
         "Help ▸ About"),
    ],
    "1.018": [
        ("Recipes are now written in blocks of 100 lines — re-export for the current PLC",
         "The PLC could not reliably read a whole recipe in one piece: it reported "
         "success while part of the program arrived empty. Once this ran roughly 900 "
         "zero-length moves with the line counter advancing normally. The recipe is now "
         "written as ten blocks of a hundred lines so the PLC can fetch and check them "
         "one at a time. An .scl exported before this update will not load into the "
         "current PLC project — export your recipes again.",
         "File ▸ Export SCL for TIA Portal (.scl)"),
        ("The recipe database question now shows what you are about to get",
         "One window replaces the old size prompt: total recipe size and lines per "
         "block, with the resulting layout spelled out as you type, plus a warning if "
         "you move away from what the PLC expects. Getting the block size wrong still "
         "passes the TIA compiler but scrambles the recipe, so the export now checks "
         "its own file and refuses to write one that does not add up.",
         "File ▸ Export SCL for TIA Portal (.scl) ▸ Recipe Database Layout"),
        ("The PLC can now tell whether the recipe it loaded is the one you exported",
         "Each recipe carries a checksum over its own lines. The PLC recomputes it "
         "after loading and refuses to run if the two disagree, which catches a recipe "
         "that arrived complete but wrong — something its line-by-line check cannot "
         "see. The number is shown when the export finishes; if the machine ever "
         "refuses a recipe, quote it and export again.",
         "File ▸ Export SCL for TIA Portal (.scl)"),
        ("Opening a program no longer changes your machine settings behind your back",
         "A saved program also stores the machine settings from the day it was saved, "
         "and opening it used to apply them silently — one operator got an old PLC line "
         "limit back this way. The part shape and operations still come from the file, "
         "but machine settings now stay as YOU have them. If the file disagrees, a "
         "window lists each one side by side; every row starts on yours, so pressing OK "
         "without reading changes nothing.",
         "File ▸ Open Project (.ssp)"),
        ("Export stops if the program uses a tool you do not have",
         "The tool library belongs to the computer, not to the program. If an operation "
         "names a tool that is not in your library, its roller reach cannot be refreshed "
         "and the operation keeps a reach calibrated on another machine — which is the "
         "clearance, so the roller could gouge the part or hit the mandrel. Export now "
         "stops and names the tool and the operations using it.",
         "File ▸ Export G-code / Export SCL"),
        ("Each recipe gets its own name, and a wrong slot is caught",
         "The program title now defaults to the data block's number instead of "
         "'SpinningCam Program' for every recipe, so the HMI can tell the operator which "
         "one is loaded. And if the block name and the file name point at different "
         "program numbers, you are asked before saving — importing that would overwrite "
         "the wrong recipe.",
         "File ▸ Export SCL for TIA Portal (.scl)"),
    ],
    "1.017": [
        ("Exported SCL now matches the machine's current PLC — re-export your recipes",
         "After the commissioning in August the PLC keeps recipes in load memory and "
         "copies the selected one across at run time. The data block written by this "
         "program is built for that: it is no longer optimised, it is marked UNLINKED "
         "so it does not eat working memory, and it is stamped version 0.2. An .scl "
         "file exported before this update will not load into the current PLC project, "
         "so export your recipes again.",
         "File ▸ Export SCL for TIA Portal (.scl)"),
        ("A recipe block you cannot watch online is normal now",
         "Because the block lives in load memory, TIA Portal will not show live values "
         "for it — there is nothing to monitor until the PLC copies the recipe into "
         "DB_SelectedRecipe. That is the intended behaviour, not a failed import.",
         "File ▸ Export SCL for TIA Portal (.scl)"),
        ("Recipe database size is still yours to choose — but keep the PLC in step",
         "The size question at export time is unchanged and still defaults to 1000. "
         "The one thing to watch: if you pick anything other than 1000, the array in "
         "DB_SelectedRecipe on the PLC has to be given the same size, otherwise the "
         "recipe copy fails while loading. The prompt and the help page now say so.",
         "File ▸ Export SCL for TIA Portal (.scl) ▸ Recipe Database Size"),
    ],
    "1.016": [
        ("Calibration ▸ Apply now really lands — and can no longer be undone by accident",
         "The Apply buttons did change the setting, but the box on the Machine or "
         "Process tab kept showing the OLD number, so it looked like nothing had "
         "happened. Worse: if you later clicked into that box and clicked away "
         "again, the old number was written back and your calibration was silently "
         "lost. The corrected value now appears in the box immediately and stays "
         "there. Worth re-checking your Program Start X/Z once after updating, in "
         "case an earlier calibration was reverted this way.",
         "Machine ▸ Touch Point Calibration ▸ Apply Correction"),
        ("Apply Blank Thickness now always corrects the real thickness",
         "With 'apply to this pass only' switched on, this one correction could be "
         "written onto a single pass instead of the actual Blank Thickness setting, "
         "leaving the real value untouched. A calibration correction is always "
         "global now, like the other four Apply buttons.",
         "Machine ▸ Touch Point Calibration ▸ Blank Thickness"),
        ("New: a Program End position",
         "The program has always finished by returning to Program Start. You can "
         "now send the roller somewhere else instead — clear of the tailstock for "
         "unloading, say. It stays on 'Same as Program Start' unless you untick "
         "that box, so your existing programs run exactly as before.",
         "Machine ▸ Program End"),
        ("Set the end position here, not in the G-Code Footer",
         "Footer text is sent to the machine exactly as you type it, so a G0 move "
         "written there is raw machine coordinates: it skips the axis direction, "
         "work offset and diameter settings, it does not follow later changes to "
         "the machine profile, and the 3D view never shows it. Program End goes "
         "through the same conversion as every other coordinate and does appear in "
         "the simulation.",
         "Machine ▸ Program End"),
        ("Program Start and Program End now show what you calibrated against",
         "These are program coordinates, so they never look like the reading on "
         "your machine's DRO — which made it hard to tell which calibration a "
         "machine profile was standing on. The last touch reading is now shown "
         "underneath, exactly as you entered it, tagged with the tool and date.",
         "Machine ▸ Program Start / Program End"),
    ],
    "1.015": [
        ("Bending and cutting now have a real start point and end point",
         "You typed a Z Position and a Plunge X, and that was it — there was no "
         "start, and no end you could see. The tool's starting point was derived "
         "behind your back from the Retract X field, which is why changing the "
         "retract changed how far the tool actually travelled under feed. Both "
         "ends are now ordinary fields you type: Start X/Z and End X/Z.",
         "Program List ▸ a cutting or bending operation"),
        ("Retract now only retracts, exactly like on a roughing pass",
         "It pulls the tool away after the move and has no effect on the distance "
         "travelled. Approach, tool change, speed and feed behave the same way "
         "they do on every other operation type.",
         "Program List ▸ a cutting or bending operation ▸ Retract X / Retract Z"),
        ("Bends can now run along Z, not just straight in",
         "Set End Z different from Start Z and the move goes diagonal or axial — "
         "what a flange bend usually needs. Leave them equal for the old purely "
         "radial plunge.",
         "Program List ▸ a cutting or bending operation ▸ End Z"),
        ("The retract in the exported program now pulls the same way the 3D view does",
         "A retract means 'pull the roller off the work', but the .nc used the sign "
         "you typed literally while the 3D view always pulled away. On this machine "
         "the roller runs on the negative side, so a POSITIVE retract sent the tool "
         "toward the part in the program while the simulation showed it clearing. "
         "The sign is now ignored: you set the distance, the machine decides the "
         "direction. If you ever worked around this by typing a negative number, "
         "your programs are unchanged — that number already pointed the right way.",
         "Program List ▸ any operation ▸ Retract X"),
        ("Cutting and bending finally show their Tool Change position",
         "The setting always worked on these operations — the machine honoured it "
         "in the generated program — but the fields were never drawn, so there was "
         "no way to set them. These are usually the operations that trigger the "
         "change, since they bring their own tool. Global / Absolute / Relative "
         "now appear here like on any other operation.",
         "Program List ▸ a cutting or bending operation ▸ Tool Change"),
        ("Your existing programs are converted on load and keep their exact path",
         "An old recipe's hidden start point is written out into the new Start X/Z "
         "fields, so the toolpath is identical — you can now see and change the "
         "number that was always there.",
         "File ▸ Open"),
    ],
    "1.014": [
        ("M-codes are no longer invisible",
         "Custom commands go into every program made for this machine but appeared "
         "nowhere you would look — not the operation list, not the PDF, not the "
         "checks. Preview & Analyze now lists every M-code the program will carry, "
         "in the order the machine runs them, each with its description. If a "
         "command you expected is missing, it shows up as a gap in that list.",
         "Help ▸ Preview & Analyze"),
        ("The back-support cylinder is one list instead of three places",
         "Its extend was a checkbox in its own section while the valve commands "
         "lived in a table further down — so the extend could be switched off "
         "while the valves kept firing at a cylinder that never came out. Extend, "
         "relax and retract are now ordinary rows in one list. Existing setups are "
         "converted automatically; nobody loses their extend.",
         "Machine ▸ Custom Commands"),
        ("New trigger: program start",
         "Fires at the very top of the program, before the tool change and before "
         "the spindle starts — for anything that has to act while the part is still "
         "stationary. A 'pass 1' trigger cannot do this: it runs with the spindle "
         "already turning.",
         "Machine ▸ Custom Commands ▸ When"),
        ("Each command row now reads as a sentence, with its own note",
         "When [pass] = [3] do [M41 P2] note [retract]. One description covers a "
         "whole M-code, so it cannot tell P1 from P2 — the note can. Press ? to "
         "read the full description of the selected row.",
         "Machine ▸ Custom Commands"),
        ("Commands aimed at a pass that does not exist now ask instead of vanishing",
         "A pass trigger is pinned to a pass number, so editing the program list can "
         "leave a command pointing past the end, where it used to be dropped in "
         "silence. Exporting now stops and offers: move it to the last pass, leave "
         "it out of this file, or cancel and fix it. Your command table is never "
         "edited for you.",
         "Export ▸ any format"),
        ("Order matters, so you can now set it",
         "Two commands on the same pass both run, top of the table first. New arrow "
         "buttons move a row up or down.",
         "Machine ▸ Custom Commands ▸ ▲ ▼"),
        ("Fixed: custom commands and M-code descriptions were not being saved",
         "Edits to either table were lost on restart unless you happened to press "
         "Save Machine Profile. They now save as soon as you make them.",
         "Machine ▸ Custom Commands / M-Code Definitions"),
        ("Calculate moved next to the 3D view",
         "It applies to the whole program but used to sit inside the Process tab, so "
         "the Machine tab had no way to recalculate without switching tabs first.",
         "Above the 3D view"),
        ("All exports in one menu",
         "G-code, SCL, recipe CSV, PDF operation sheet and STL were split between "
         "the File menu and buttons at the bottom of the Process tab.",
         "Export ▸"),
        ("'Why is my pass weird?' is now called Preview & Analyze",
         "Same checks, plus the M-code listing — it covers more than passes now.",
         "Help ▸ Preview & Analyze"),
    ],
    "1.013": [
        ("Every number in the pass table now explains itself",
         "Click any cell and a line underneath says where that number came from — "
         "the operation panel, the progressive fan, follow-blank, or set by hand on "
         "that one pass — and what it overrode. Previously the Source column could "
         "only say 'something on this pass is manual', never which value.",
         "Program List ▸ right-click an operation ▸ Passes ▦ ▸ click a cell"),
        ("New: a check that finds settings hiding inside a program",
         "Lists every value that did not come from the operation panel: a reach or "
         "angle set by hand on one pass, old hidden overrides, negative clearances, "
         "and roller reach short enough to dig into the part. Double-click a line to "
         "jump to that operation, or Copy report to send it on.",
         "Help ▸ Why is my pass weird?"),
        ("The value that does not fit is shown in red",
         "A setting changed by hand on EVERY pass is a ramp you built on purpose, so "
         "it stays grey. A setting changed on only SOME passes is the one that "
         "usually causes the surprise — it turns red with a ◆ marker, sorts to the "
         "top of the check, and the ◆ appears on that exact cell in the pass table.",
         "Help ▸ Why is my pass weird?  /  Passes ▦"),
        ("Fixed: the pass table could show a reach the machine never used",
         "On operations that follow the blank edge, the table ignored a rule the "
         "machine applies near the base of the part, so it could display around 10 mm "
         "where the machine actually ran nearly 40 mm. The table now matches.",
         "Program List ▸ right-click an operation ▸ Passes ▦"),
    ],
    "1.012": [
        ("Roughing passes can curl at the end instead of running straight",
         "The exit stays dead straight until a point you choose, then curls away "
         "at the radius you set. The straight part runs smoother and faster on the "
         "machine; the curl near the sheet edge forms a curved side, which is "
         "stiffer than a straight one. Leave the radius empty and nothing changes.",
         "Program List ▸ a roughing operation ▸ Curl Radius"),
        ("The curl can ease in instead of bending all at once",
         "Set an end radius as well and the curve tightens gradually toward the "
         "sheet edge. Leaving the first radius empty starts the curl perfectly "
         "straight and eases into the bend — smoothest on the machine and on the part.",
         "Program List ▸ a roughing operation ▸ Curl R End"),
        ("Saved G-code is no longer affected by PLC mode",
         "The .nc file is now always full resolution, so a G-code viewer shows the "
         "real path. Before, switching PLC mode on also simplified the saved .nc, "
         "which made curves look like straight lines. The PLC still gets its "
         "simplified program from the SCL export, as it always did.",
         "File ▸ Save G-Code"),
        ("New: see exactly what the PLC will receive",
         "Shows the intended path and the PLC recipe on top of each other, with "
         "every point the PLC gets marked, the tolerance and line count in use, and "
         "a warning for any curve too small to survive simplification.",
         "Tools ▸ SCL Inspector"),
    ],
    "1.011": [
        ("The operation table columns can be reordered",
         "Click a column, then move it left or right with the ◀ / ▶ buttons — "
         "bring the ones you watch most to the front instead of scrolling right "
         "to reach them. The order is saved with the program. The ☑ tick column "
         "always stays first.",
         "Program List ▸ Customize… ▸ Column Order"),
        ("This window is easier to read",
         "Each change is now a short headline, a plain sentence, and the place "
         "to click for it.",
         "Shown once after every update"),
    ],
    "1.010": [
        ("Retract is now set per operation",
         "Roughing, finishing, cutting and bending each retract by their own "
         "amount. The old global retract on the Machine tab is gone — existing "
         "programs are migrated and keep the retract they had before.",
         "Program List ▸ select an operation ▸ Retract X / Retract Z"),
        ("Every pass can be edited on its own",
         "Change P1_Z, Extend, Clearance, Angle and Reach for any single pass.",
         "Program List ▸ right-click an operation ▸ Passes ▦"),
        ("Fill many passes at once",
         "\"Set all…\" gives every pass the same value. \"Progressive…\" ramps "
         "smoothly from the first pass to the last. Set all on P1_Z plus "
         "Progressive on Extend builds an anchored sweep — every pass starts in "
         "the same place and reaches a little further.",
         "Passes ▦ ▸ Fill"),
        ("A 2D preview draws the passes as you edit",
         "The picture at the bottom of the pass table updates while you type, "
         "before you apply anything.",
         "Passes ▦ ▸ bottom of the window"),
        ("The exported PDF now lists the parameters",
         "Full operation parameters are printed next to the toolpath plot, so "
         "two parameter sets can be compared side by side. On export you pick "
         "which parameters to include, and the choice is remembered.",
         "Process & Visual ▸ Export PDF"),
    ],
    "1.009": [
        "Tool-change position can now be set per operation (Program tab → Tool Change): retract to home (default), to an exact X/Z point, or to an offset from the last pass. Only affects operations whose tool differs from the one before.",
        "New 'Simultaneous XZ' option retracts both axes together in one diagonal move; the retract path is collision-checked and warns if a tool could strike the part (advisory only).",
        "Simulation now plays at the program's real feeds and rapid rate, pauses at each tool change to show which tool takes over, and the sim speed is a typed × multiplier with a 'Process time' readout.",
    ],
    "1.008": [
        "SCL export now writes a turret / tool table into every recipe header — set it up in Machine ▸ Turret / Tool Table, or auto-fill it from your tools.",
        "Export is blocked if a program uses a tool not assigned to a turret slot, and tool IDs are limited to 1–255. (Recipes made before this version have no tool table and must be re-exported.)",
        "A tool's color now shows on the roller during simulation, picked from a color drop-down.",
    ],
    "1.007": [
        "Unite (right-click → Unite) combines two or more operations into one — the opposite of Split. Re-joining split chunks restores the original exactly; when operations differ, a dialog lets you choose how each field merges.",
        "PLC Auto-tune (Machine tab) automatically fits the point-reduction tolerance to keep a program under your PLC's line limit, and never reduces clearance below the normal G-code (it warns instead).",
    ],
    "1.006": [
        "Camera controls overhauled: every angle is reachable with on-screen buttons (Horizontal / Vertical / Roll / Zoom), views no longer snap back, and the vertical-tilt and swapped-button bugs are fixed.",
        "Saved Views: store named camera angles and recall them with '＋ Save current view…' or number keys 1–9 (remembered between sessions).",
        "Customize… can now highlight a parameter's label with a colored border.",
    ],
    "1.005": [
        "Undo / Redo for operation-list actions (↶/↷, Ctrl+Z / Ctrl+Y) — up to 50 steps back.",
        "Batch edit one parameter across many operations at once (tick the ☑ column or select rows) as a single undo step; Copy duplicates operations in place; operations can now be named.",
        "Operation Library: save operations under names and reuse them in any program (tool reach re-synced on insert).",
        "Reach controls simplified: a Manual / Follow-blank selector, an exit-mode line, and a clearer Pass Diagram.",
    ],
    "1.004": [
        "Reach authoring reworked: one 'Reach' value per pass, a Reach⟲ estimate from the blank flange, 'Reach follows blank' to track the edge automatically, and a reach factor.",
        "Angle⟲ fills the fan-end angle from the mandrel surface; Continue ⤵ starts a new operation from the previous one's end; Split… breaks a multi-pass operation into editable chunks.",
        "Clamp-zone warning + 3D band marks the counter-press region that must not be machined.",
    ],
}


def _parse(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except (TypeError, ValueError):
        return (0,)


def entries_since(seen_version, current_version):
    """Return ``[(version, [lines]), ...]`` for every changelog version newer than
    ``seen_version`` up to and including ``current_version``, newest first. Empty when the
    user has already seen the current version."""
    seen, cur = _parse(seen_version), _parse(current_version)
    out = [(v, lines) for v, lines in CHANGELOG.items() if seen < _parse(v) <= cur]
    out.sort(key=lambda kv: _parse(kv[0]), reverse=True)
    return out
