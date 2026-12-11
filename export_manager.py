"""
Export Manager for SpinningCam.
Provides STL export for part preview, PDF export for operation sheets,
Recipe export for PLC integration, and SCL export for TIA Portal.
"""
import os
import datetime
from typing import Optional, Tuple
import numpy as np
import pyvista as pv
from fpdf import FPDF
from gcode_to_recipe import GCodeToRecipeConverter
from recipe_to_scl import GCodeToSCLConverter
from path_generator import op_builds_back_pass


class ExportManager:
    """Handles exporting spun part preview and operation sheets."""

    @staticmethod
    def export_stl(shell_mesh, filepath: str) -> bool:
        """
        Export the shell mesh as an STL file.
        
        Args:
            shell_mesh: PyVista mesh (PolyData or StructuredGrid) of the spun part shell.
            filepath: Output STL file path.
            
        Returns:
            True if export successful, False otherwise.
        """
        try:
            if shell_mesh is None:
                return False
            
            # Convert StructuredGrid to PolyData surface if needed
            if hasattr(shell_mesh, 'extract_surface'):
                surface = shell_mesh.extract_surface()
            else:
                surface = shell_mesh
            
            # Ensure it's triangulated for STL
            triangulated = surface.triangulate()
            triangulated.save(filepath)
            return True
        except Exception as e:
            print(f"STL Export Error: {e}")
            return False

    @staticmethod
    def export_pdf(params: dict, paths: list, filepath: str, tools: list = None, mandrel_mgr=None,
                   tilt_angles: list = None, param_selection=None) -> bool:
        """
        Export an operation sheet PDF for shop floor use.

        Args:
            params: Current parameters dictionary.
            paths: List of calculated toolpaths.
            filepath: Output PDF file path.
            tools: Optional list of tool definitions.
            tilt_angles: Optional per-path tilt arrays (path_gen.last_tilt_angles),
                index-aligned with paths; None on plain XZ machines.

        Returns:
            True if export successful, False otherwise.
        """
        try:
            pdf = SpinningCamPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()
            
            # Title
            pdf.set_font("Helvetica", "B", 16)
            pdf.cell(0, 10, "SoftSpinner - Operation Sheet", ln=True, align="C")
            pdf.ln(5)
            
            # Date/Time
            pdf.set_font("Helvetica", "", 10)
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            pdf.cell(0, 6, f"Generated: {now}", ln=True)
            pdf.ln(5)
            
            # Geometry & Process Section
            pdf.section_header("Geometry & Process")
            pdf.info_row("Blank Radius", f"{params.get('blank_radius', 0):.1f} mm")
            pdf.info_row("Part Thickness", f"{params.get('final_part_thickness_on_mandrel', 0):.1f} mm")
            pdf.ln(3)

            # Operations Section
            operations = params.get("operations", [])
            pdf.section_header(f"Operations ({len(operations)} total)")

            for i, op in enumerate(operations):
                op_type = op.get("type", "unknown").capitalize()
                enabled = op.get("enabled", True)
                is_cb = op.get("type", "roughing") in ("cutting", "bending")
                count = op.get("count", 1)
                tool_id = op.get("tool_id", "T0101")
                r_tool = op.get("r_tool", 25.0)
                has_back = op_builds_back_pass(op)

                label = f"{i+1}. {op_type}"
                if not enabled:
                    label += "  [DISABLED]"

                pdf.set_font("Helvetica", "B", 10)
                pdf.cell(0, 6, label, ln=True)
                pdf.set_font("Helvetica", "", 9)
                pdf.cell(10)
                pass_desc = f"{count} passes"
                if has_back:
                    pass_desc += f" + {count} back"
                pdf.cell(0, 5, f"{pass_desc}  |  Tool: {tool_id}  |  Rr: {r_tool:.1f} mm", ln=True)

            pdf.ln(3)

            # Full per-op parameter dump (#88): every key/value, sorted, so two
            # exported PDFs can be diffed to compare parameter sets. The flat
            # param_selection (from the export-time dialog) narrows it.
            pdf.add_op_parameters(params, param_selection)

            # Path Summary
            pdf.section_header("Path Summary")
            total_points = sum(len(p) for p in paths) if paths else 0
            total_fwd = 0
            total_back = 0
            for op in operations:
                if not op.get("enabled", True):
                    continue
                is_cb = op.get("type", "roughing") in ("cutting", "bending")
                c = 1 if is_cb else int(op.get("count", 1))
                total_fwd += c
                if op_builds_back_pass(op):
                    total_back += c
            actual_total = len(paths)
            if total_back > 0:
                pdf.info_row("Total Passes", f"{actual_total}  ({total_fwd} forward + {total_back} back)")
            else:
                pdf.info_row("Total Passes", str(actual_total))
            pdf.info_row("Total Points", str(total_points))
            pdf.ln(3)

            # Tilt (B axis) per-pass reference — tilt-arm machines only
            if tilt_angles is not None and any(t is not None and len(t) > 0 for t in tilt_angles):
                _b_sign = float(params.get("tilt_b_sign", 1.0))
                _b_home = float(params.get("tilt_b_home", 0.0))
                pdf.section_header("Tilt B Axis - Per Pass (start -> end)")
                for pi, ta in enumerate(tilt_angles):
                    if ta is None or len(ta) == 0:
                        continue
                    b0 = float(ta[0]) * _b_sign + _b_home
                    b1 = float(ta[-1]) * _b_sign + _b_home
                    pdf.info_row(f"Pass {pi + 1}", f"B {b0:8.2f} deg  ->  {b1:8.2f} deg")
                pdf.ln(3)

            # (Machine Settings / Calibration / G-Code Templates sections removed
            # 2026-07-23 per user — retract is per-operation now, and those globals
            # aren't wanted on the sheet.)

            # 2D Path Diagram
            if paths and any(len(p) >= 2 for p in paths):
                pdf.add_page()
                pdf.add_path_diagram(paths, params, mandrel_mgr)

            # Save
            pdf.output(filepath)
            return True
            
        except Exception as e:
            print(f"PDF Export Error: {e}")
            return False

    @staticmethod
    def export_recipe(gcode_filepath: str, recipe_filepath: Optional[str] = None) -> Tuple[bool, dict]:
        """
        Export G-code as PLC Recipe format (CSV).
        
        Converts text-based G-code to compact numerical recipe format for 
        Siemens S7-1200 PLC. This saves ~50% memory and eliminates string 
        parsing overhead on the PLC.
        
        Recipe Format:
            X,Z,F,CMD where CMD is:
            0  = G0 (Rapid move)
            1  = G1 (Linear interpolation)
            10 = Tool change
            99 = Program end
        
        Args:
            gcode_filepath: Path to the input .nc G-code file
            recipe_filepath: Output .csv path (auto-generated if None)
            
        Returns:
            Tuple of (success: bool, stats: dict with conversion statistics)
        """
        try:
            converter = GCodeToRecipeConverter()
            output_path = converter.convert_file(gcode_filepath, recipe_filepath)
            stats = converter.get_statistics()
            return True, stats
        except FileNotFoundError:
            print(f"Recipe Export Error: File not found: {gcode_filepath}")
            return False, {}
        except Exception as e:
            print(f"Recipe Export Error: {e}")
            return False, {}

    @staticmethod
    def export_scl(gcode_filepath: Optional[str] = None,
                   scl_filepath: Optional[str] = None,
                   db_name: str = "DB_RecipeProgram1",
                   program_title: str = "SpinningCam Program",
                   force: bool = False,
                   params: dict = None,
                   custom_array_size: int = None,
                   gcode_string: Optional[str] = None,
                   chunk_size: int = None,
                   emit_checksum: bool = True,
                   emit_pass_markers: bool = False,
                   continuous_motion: Optional[dict] = None) -> Tuple[bool, dict]:
        """
        Export G-code as SCL Data Block for TIA Portal.
        
        Converts G-code to SCL format that can be imported into TIA Portal
        as an External Source File and generated as a Data Block.
        
        TIA Portal Import Steps:
            1. Copy .scl file to project folder
            2. Right-click "External Source Files" → Add new external file
            3. Select the .scl file
            4. Right-click imported file → Generate blocks from source
        
        Args:
            gcode_filepath: Path to the input .nc G-code file
            scl_filepath: Output .scl path (auto-generated if None)
            db_name: Data Block name (e.g., "DB_RecipeProgram1")
            program_title: Human-readable program title
            force: If True, ignore line count limit warnings
            custom_array_size: Total recipe capacity in elements
            chunk_size: Recipe lines per declared array (Lines1..LinesN);
                None/0 = legacy single Lines array. Must match the PLC loader.
            emit_checksum: Write the RecipeHeader integrity fields. Escape hatch
                only — the PLC UDT must carry them before such a file imports.
            emit_pass_markers: Insert CMD=50/51 op and pass markers so the HMI can
                show "Op 2 of 5 / Pass 3 of 10". Costs one recipe line per op and
                per pass. Off by default; off is byte-identical to a build without
                the feature. See letter_spinningcam_pass_markers.md.
            continuous_motion: ``recipe_to_scl.continuous_settings(params)``, or
                None (default). When given, cutting G1 lines become CMD=2 and
                corner feeds are planned -- a file ONLY the experimental
                continuous-motion PLC can run. No line is added or removed. See
                letter_spinningcam_velocity_path.md.

        Returns:
            Tuple of (success: bool, stats: dict with conversion statistics)
            If line limit exceeded and force=False, stats will contain 'limit_exceeded' key
        """
        try:
            converter = GCodeToSCLConverter(emit_pass_markers=emit_pass_markers,
                                            continuous_motion=continuous_motion)
            if gcode_string is not None:
                # In-memory path: no file read needed
                converter.parse_gcode(gcode_string)
                scl_code = converter.generate_scl(
                    db_name, program_title,
                    force=force, params=params,
                    custom_array_size=custom_array_size,
                    chunk_size=chunk_size,
                    emit_checksum=emit_checksum
                )
                from pathlib import Path
                out_path = Path(scl_filepath)
                with open(out_path, 'w', encoding='utf-8') as f:
                    f.write(scl_code)
                rapid_count  = sum(1 for l in converter.lines if l.cmd == 0)
                linear_count = sum(1 for l in converter.lines if l.cmd in (1, 2))
                tool_count   = sum(1 for l in converter.lines if l.cmd == 10)
                from recipe_to_scl import chunk_geometry, recipe_checksum
                stats = {
                    'total_lines': len(converter.lines),
                    'rapid_moves': rapid_count,
                    'linear_moves': linear_count,
                    'tool_changes': tool_count,
                    'pass_markers': sum(1 for l in converter.lines if l.cmd in (50, 51)),
                    'continuous': converter.continuous_stats,
                    'db_name': db_name,
                    'scl_size_bytes': len(scl_code.encode('utf-8')),
                    'estimated_plc_bytes': len(converter.lines) * 12,
                    'geometry': chunk_geometry(len(converter.lines),
                                               custom_array_size, chunk_size),
                    'checksum': (recipe_checksum(converter.lines, len(converter.lines))
                                 if emit_checksum else None),
                }
                return True, stats
            output_path, stats = converter.convert_file(
                gcode_filepath,
                scl_filepath,
                db_name=db_name,
                program_title=program_title,
                force=force,
                params=params,
                custom_array_size=custom_array_size
            )
            return True, stats
        except FileNotFoundError:
            print(f"SCL Export Error: File not found: {gcode_filepath}")
            return False, {}
        except ValueError as e:
            error_msg = str(e)
            # Check if this is a limit exceeded error
            if error_msg.startswith("LIMIT_EXCEEDED:"):
                parts = error_msg.split(":")
                return False, {
                    'limit_exceeded': True,
                    'actual_lines': int(parts[1]),
                    'max_lines': int(parts[2])
                }
            if error_msg.startswith("TOOL_TABLE:"):
                # Turret/tool-table misconfiguration — the recipe would be rejected
                # by the PLC (16#0311 / pre-scan). Surface the message, don't write.
                return False, {
                    'tool_table_error': True,
                    'message': error_msg[len("TOOL_TABLE:"):]
                }
            if error_msg.startswith("GEOMETRY:"):
                # The generated file failed its own chunk-mapping self-check. A
                # scrambled recipe compiles cleanly in TIA, so nothing is written.
                return False, {
                    'geometry_error': True,
                    'message': ("The generated recipe failed its chunk-geometry "
                                "self-check and was NOT written:\n\n"
                                + error_msg[len("GEOMETRY:"):])
                }
            if error_msg.startswith("PARAM_RANGE:"):
                # A custom command's P does not fit the PLC's Param Byte. The CAM
                # will not quietly ship a different number than the one typed —
                # say which command, and let the user fix it.
                _, _mcode, _p = error_msg.split(":", 2)
                return False, {
                    'param_range_error': True,
                    'message': (f"{_mcode} P{_p}: P must be a whole number "
                                f"between 0 and 255 (the PLC Param is one byte). "
                                f"Fix the custom command in the Machine tab.")
                }
            if error_msg.startswith("CONT_ZERO_FEED:"):
                # The continuous-motion PLC refuses a CMD=2 with F = 0 at pre-scan,
                # so the whole recipe would not start. Refuse here instead.
                _line = error_msg.split(":", 1)[1]
                return False, {
                    'continuous_zero_feed': True,
                    'line': int(_line),
                    'message': (f"Recipe line {_line} is a cutting move with feed 0. "
                                f"The continuous-motion PLC refuses such a recipe. "
                                f"Give that operation a feed, or turn off "
                                f"'Continuous-motion export' in the Machine tab.")
                }
            if error_msg.startswith("RESERVED_CMD:"):
                # M96/M97/M98 are the PLC's recipe-chain markers; one written by
                # hand anywhere is a format error on the PLC side.
                return False, {
                    'param_range_error': True,
                    'message': (f"{error_msg.split(':', 1)[1]}: the PLC reserves 96, 97 "
                                f"and 98 for recipe chaining. Change the custom "
                                f"command in the Machine tab.")
                }
            if error_msg.startswith("MARKER_RANGE:"):
                # An op or pass number above 255 cannot be sent in the PLC's Param
                # byte. Wrapping it would put a confidently wrong number on the
                # operator's screen, so refuse and let them switch markers off.
                _, _n, _max = error_msg.split(":", 2)
                return False, {
                    'marker_range_error': True,
                    'message': (f"This program has {_n} operations or passes, and the "
                                f"pass-marker number must fit 0-{_max} (the PLC Param "
                                f"is one byte).\n\nTurn off 'Emit pass markers' in the "
                                f"Machine tab to export this program.")
                }
            print(f"SCL Export Error: {e}")
            return False, {}
        except Exception as e:
            print(f"SCL Export Error: {e}")
            return False, {}

    @staticmethod
    def auto_fit_plc_tolerance(path_gen, params, target_lines, floor_clearance,
                               tol_min=0.001, tol_max=8.0, iters=18,
                               emit_pass_markers=False):
        """Find the SMALLEST plc_tolerance whose emitted SCL recipe line count is
        <= target_lines, then verify the decimated path's clearance is no worse
        than the full-resolution path (floor_clearance).

        This FILLS the line budget: because line count is monotonically
        non-increasing in tolerance, the smallest tolerance that still fits the
        budget yields the count CLOSEST TO target_lines from below (and retains the
        MOST clearance). tol_min is a near-zero floor (0.001 mm ≈ no decimation), so
        the search starts from the full-resolution "very large program" and coarsens
        only as far as the budget forces — regardless of the manually entered
        plc_tolerance. So we bisect on the budget alone and check clearance once at
        the result. Note: line count is quantized, so the result lands at or just
        below target_lines, not necessarily exactly on it.

        Returns a dict:
          status : 'no_reduction_needed' | 'ok' | 'clearance_limited' | 'infeasible_budget'
          tolerance, lines, min_clearance, floor
        Pure/read-only w.r.t. persistent state (operates on a params copy).

        RUNS ON THE UI THREAD (`export_scl_action`, between two modal dialogs and
        with no progress bar), so every avoidable evaluation is a visible freeze.
        Two things it therefore no longer does:

        * measure the clearance on every probe. The bisection threw it away — the
          paragraph above always said "check clearance once at the result", and
          now the code agrees with it. Up to 21 measurements became 1.
        * keep splitting after the budget is EXACTLY filled. `n_hi ==
          target_lines` is optimal by definition, so there is nothing left to
          find; on a recipe that lands exactly this ends the search early, and
          otherwise it costs one comparison.

        WHAT IT DELIBERATELY STILL DOES: the full `iters` halvings when the count
        does not land exactly. A coarser stop was tried — give up once the
        bracket is under a micrometre, on the grounds that no operator can mean a
        finer tolerance — and it was WRONG: with the answer near 0.067 mm a
        1 µm bracket is 1.5% of the tolerance, and the fit came back with 109
        lines where the full search finds 115. Filling the budget is the whole
        promise of this function, so the extra halvings stay.
        `_test_decimation.py` compares against a longhand copy of the old search
        and would have caught it either way.
        """
        from recipe_to_scl import GCodeToSCLConverter
        base = dict(params)
        base["plc_mode"] = True
        eps = 1e-6

        def _eval(tol, with_clearance=False):
            """Recipe line count at `tol`, and its clearance only when asked.

            measure_min_clearance reads `last_plc_paths`, which the emission has
            just filled with the exact chords this tolerance would ship — so the
            two must stay in this order, and the clearance cannot be deferred to
            a later call without re-emitting.
            """
            p = dict(base)
            p["plc_tolerance"] = tol
            p["plc_exit_tolerance"] = tol
            # for_recipe: the budget must count the SAME lines the real export
            # writes, or the fitted tolerance is measured against a program two
            # lines longer than the one that ships.
            gcode = path_gen.generate_gcode(params=p, for_recipe=True)
            # Markers are counted here, not subtracted from the target afterwards.
            # Their number does not depend on the tolerance (thinning removes
            # points INSIDE a pass, never a whole pass), so counting them on every
            # probe reserves exactly the right number of slots up front — and it
            # cannot drift out of step with what the export actually writes.
            conv = GCodeToSCLConverter(emit_pass_markers=emit_pass_markers)
            conv.parse_gcode(gcode)
            if not with_clearance:
                return len(conv.lines), None
            return len(conv.lines), path_gen.measure_min_clearance(
                getattr(path_gen, "last_plc_paths", None) or [], p)

        # Full-resolution (near-zero tolerance) path already within budget →
        # nothing to coarsen; the geometry simply can't produce more lines. Both
        # early exits report a clearance, so they ask for it on their ONE probe
        # rather than emitting a second time to fetch it.
        n_fine, cl_fine = _eval(tol_min, with_clearance=True)
        if n_fine <= target_lines:
            return {"status": "no_reduction_needed", "tolerance": tol_min,
                    "lines": n_fine, "min_clearance": cl_fine, "floor": floor_clearance}

        # Even the coarsest tolerance cannot reach the budget.
        n_coarse, cl_coarse = _eval(tol_max, with_clearance=True)
        if n_coarse > target_lines:
            return {"status": "infeasible_budget", "tolerance": tol_max,
                    "lines": n_coarse, "min_clearance": cl_coarse, "floor": floor_clearance}

        # Bisect for the smallest tolerance that fits the budget.
        lo, hi = tol_min, tol_max      # count(lo) > target, count(hi) <= target
        n_hi = n_coarse                # the line count that goes with `hi`
        for _ in range(iters):
            if n_hi == target_lines:
                break                  # budget exactly filled — cannot do better
            mid = 0.5 * (lo + hi)
            n, _ = _eval(mid)
            if n <= target_lines:
                hi, n_hi = mid, n      # fits → try finer (smaller tol = more fidelity)
            else:
                lo = mid               # too many lines → need coarser
        # One last emission, for the clearance the loop never needed. Its line
        # count must equal n_hi; if it ever does not, the emission is not
        # deterministic in the tolerance and this whole search is unsound, so
        # take the fresh number rather than the remembered one.
        n_star, cl_star = _eval(hi, with_clearance=True)
        status = "ok" if cl_star >= floor_clearance - eps else "clearance_limited"
        return {"status": status, "tolerance": hi, "lines": n_star,
                "min_clearance": cl_star, "floor": floor_clearance}

    @staticmethod
    def auto_fit_chain_tolerance(path_gen, params, slots, cap, floor_clearance,
                                 tol_min=0.001, tol_max=8.0, iters=18,
                                 emit_pass_markers=False):
        """``auto_fit_plc_tolerance`` for a recipe chain (recipe_chain.py).

        The budget is ``slots`` slots of ``cap`` lines each, split only where an
        operation or a pass begins — so it is not ``slots * cap`` lines: a pass
        that does not fit the rest of a slot starts the next one. The question
        each probe asks is therefore "how many slots does the program need at
        this tolerance", and the answer is the SMALLEST tolerance that needs no
        more than ``slots`` (user decision 2026-12-10: the user picks the slot
        count, the point reduction follows it; with slots to spare the program
        keeps full resolution).

        No "exactly filled" early exit like the single-slot search: needing
        exactly ``slots`` slots does not mean a finer tolerance would not.

        Returns the same keys as ``auto_fit_plc_tolerance`` plus ``stages``
        (slots needed at the result, None when even tol_max cannot fit), and
        ``gcode`` (the recipe G-code at that tolerance, so the caller does not
        emit it again).
        """
        from recipe_to_scl import GCodeToSCLConverter
        from recipe_chain import ChainProgram
        base = dict(params)
        base["plc_mode"] = True
        eps = 1e-6
        big = 10 ** 6

        def _eval(tol, with_clearance=False):
            p = dict(base)
            p["plc_tolerance"] = tol
            p["plc_exit_tolerance"] = tol
            gcode = path_gen.generate_gcode(params=p, for_recipe=True)
            conv = GCodeToSCLConverter(emit_pass_markers=emit_pass_markers)
            conv.parse_gcode(gcode)
            need = ChainProgram(conv.lines, conv.boundaries,
                                emit_pass_markers).stages_needed(cap)
            cl = (path_gen.measure_min_clearance(
                getattr(path_gen, "last_plc_paths", None) or [], p)
                if with_clearance else None)
            return (need if need is not None else big), len(conv.lines), cl, gcode

        need, n, cl, g = _eval(tol_min, with_clearance=True)
        if need <= slots:
            return {"status": "no_reduction_needed", "tolerance": tol_min, "lines": n,
                    "stages": need, "min_clearance": cl, "floor": floor_clearance,
                    "gcode": g}
        need, n, cl, g = _eval(tol_max, with_clearance=True)
        if need > slots:
            return {"status": "infeasible_budget", "tolerance": tol_max, "lines": n,
                    "stages": None if need >= big else need,
                    "min_clearance": cl, "floor": floor_clearance, "gcode": g}

        lo, hi = tol_min, tol_max      # need(lo) > slots, need(hi) <= slots
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if _eval(mid)[0] <= slots:
                hi = mid
            else:
                lo = mid
        need, n, cl, g = _eval(hi, with_clearance=True)
        status = "ok" if cl >= floor_clearance - eps else "clearance_limited"
        return {"status": status, "tolerance": hi, "lines": n, "stages": need,
                "min_clearance": cl, "floor": floor_clearance, "gcode": g}


class SpinningCamPDF(FPDF):
    """Custom PDF class with helper methods for operation sheets."""
    
    def section_header(self, title: str):
        """Add a section header with background color."""
        self.set_fill_color(70, 130, 180)  # Steel blue
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, f"  {title}", ln=True, fill=True)
        self.set_text_color(0, 0, 0)
        self.ln(2)
    
    def info_row(self, label: str, value: str):
        """Add a label: value row."""
        self.set_font("Helvetica", "", 9)
        self.cell(50, 5, f"{label}:")
        self.set_font("Helvetica", "B", 9)
        self.cell(0, 5, value, ln=True)

    @staticmethod
    def _fmt_val(v):
        """Compact, latin-1-safe string for a parameter value (core PDF fonts are
        latin-1 only, so any stray unicode is replaced rather than crashing)."""
        if isinstance(v, bool):
            s = "yes" if v else "no"
        elif isinstance(v, float):
            s = f"{v:g}"
        elif isinstance(v, (list, dict)):
            s = f"<{type(v).__name__}:{len(v)}>"
        else:
            s = str(v)
        if len(s) > 24:
            s = s[:23] + "~"
        return s.encode("latin-1", "replace").decode("latin-1")

    def add_op_parameters(self, params: dict, param_selection=None):
        """Full per-operation parameter dump — every key/value of every operation,
        keys sorted for stable diffing so two exported PDFs can be compared
        side-by-side to see exactly what changed between parameter sets (#88).

        ``param_selection`` (a set/list of keys) limits the dump to those keys —
        the flat selection chosen in the export-time dialog. None or empty means
        show everything (the default / first-run behavior)."""
        ops = params.get("operations", []) or []
        if not ops:
            return
        self.section_header("Operation Parameters")
        # Bulky/derived keys that add noise rather than comparison value.
        _skip = {"pass_edits", "pass_overrides", "zones", "type", "name", "enabled"}
        sel = set(param_selection) if param_selection else None
        avail = self.w - self.l_margin - self.r_margin
        col_w = avail / 2.0
        for i, op in enumerate(ops):
            if not isinstance(op, dict):
                continue
            title = f"{i + 1}. {str(op.get('type', '?')).capitalize()}"
            nm = op.get("name")
            if nm:
                title += f'  "{self._fmt_val(nm)}"'
            if not op.get("enabled", True):
                title += "  [DISABLED]"
            self.ln(1)
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(30, 30, 30)
            self.cell(0, 5, title.encode("latin-1", "replace").decode("latin-1"), ln=True)
            self.set_font("Courier", "", 7)
            self.set_text_color(0, 0, 0)
            items = [f"{k}: {self._fmt_val(op[k])}"
                     for k in sorted(op.keys())
                     if k not in _skip and (sel is None or k in sel)]
            for j in range(0, len(items), 2):
                self.cell(col_w, 4, items[j])
                self.cell(col_w, 4, items[j + 1] if j + 1 < len(items) else "", ln=True)
        self.ln(2)

    def _draw_diagram(self, title: str, valid_paths: list, x_min_data: float, x_max_data: float,
                      z_min_data: float, z_max_data: float, draw_h: float,
                      center_x: float, mandrel_mgr, pad_factor: float = 0.06,
                      path_colors: list = None):
        """Shared helper — draws one labelled XZ diagram at the current Y position."""
        x_rng0 = max(x_max_data - x_min_data, 1.0)
        z_rng0 = max(z_max_data - z_min_data, 1.0)
        x_pad  = x_rng0 * pad_factor
        z_pad  = z_rng0 * pad_factor
        x_min  = x_min_data - x_pad;  x_max = x_max_data + x_pad
        z_min  = z_min_data - z_pad;  z_max = z_max_data + z_pad
        x_rng  = x_max - x_min
        z_rng  = z_max - z_min

        lm        = self.l_margin
        tick_lw   = 16.0
        draw_left = lm + tick_lw
        draw_w    = self.w - self.l_margin - self.r_margin - tick_lw

        # --- Diagram title (drawn before capturing draw_top) ---
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(40, 40, 40)
        self.set_x(draw_left)
        self.cell(0, 5, title, ln=True)

        draw_top = self.get_y()
        sz = draw_w / z_rng
        sx = draw_h / x_rng

        def to_pdf(x, z):
            return draw_left + (z - z_min) * sz, draw_top + draw_h - (x - x_min) * sx

        # --- Grid ---
        self.set_line_width(0.15)
        self.set_draw_color(220, 220, 220)
        for i in range(6):
            px, _ = to_pdf(x_min, z_min + i * z_rng / 5)
            self.line(px, draw_top, px, draw_top + draw_h)
        for i in range(5):
            _, py = to_pdf(x_min + i * x_rng / 4, z_min)
            self.line(draw_left, py, draw_left + draw_w, py)

        # --- Mandrel profile ---
        if mandrel_mgr is not None and mandrel_mgr.profile_z is not None and len(mandrel_mgr.profile_z) > 1:
            self.set_draw_color(80, 80, 80)
            self.set_line_width(1.2)
            prev = None
            for mz, mr in zip(mandrel_mgr.profile_z, mandrel_mgr.profile_r):
                px, py = to_pdf(center_x + float(mr), float(mz))
                if prev:
                    self.line(prev[0], prev[1], px, py)
                prev = (px, py)

        # --- Toolpaths ---
        pal = [(65,105,225),(210,50,50),(40,160,40),(200,110,0),(120,0,180),(0,150,150)]
        self.set_line_width(0.4)
        for idx, path in enumerate(valid_paths):
            color_key = path_colors[idx] if (path_colors and idx < len(path_colors)) else idx
            r, g, b = pal[color_key % len(pal)]
            self.set_draw_color(r, g, b)
            prev = None
            for pt in path:
                px, py = to_pdf(float(pt[0]), float(pt[2]))
                if prev:
                    self.line(prev[0], prev[1], px, py)
                prev = (px, py)

        # --- Border ---
        self.set_draw_color(80, 80, 80)
        self.set_line_width(0.5)
        self.rect(draw_left, draw_top, draw_w, draw_h)

        # --- Z tick labels ---
        self.set_font("Helvetica", "", 6)
        self.set_text_color(60, 60, 60)
        for i in range(6):
            z_val = z_min + i * z_rng / 5
            px, _ = to_pdf(x_min, z_val)
            self.set_xy(px - 6, draw_top + draw_h + 1)
            self.cell(12, 3, f"{z_val:.0f}", align="C")

        # --- X tick labels ---
        for i in range(5):
            x_val = x_min + i * x_rng / 4
            _, py = to_pdf(x_val, z_min)
            self.set_xy(lm, py - 1.5)
            self.cell(tick_lw - 2, 3, f"{x_val:.0f}", align="R")

        # --- Axis titles ---
        self.set_font("Helvetica", "B", 7)
        self.set_text_color(40, 40, 40)
        self.set_xy(draw_left + draw_w / 2 - 8, draw_top + draw_h + 5)
        self.cell(16, 4, "Z (mm)", align="C")
        self.set_xy(lm, draw_top + draw_h / 2 - 2)
        self.cell(tick_lw - 2, 4, "X (mm)", align="C")

        # Advance cursor past diagram + labels
        self.set_xy(lm, draw_top + draw_h + 11)

    def add_path_diagram(self, paths: list, params: dict, mandrel_mgr=None):
        """Draw two XZ-plane diagrams: general view (full mandrel) + close view (passes only)."""
        valid_paths = [p for p in paths if len(p) >= 2]
        if not valid_paths:
            return

        self.section_header("2D Path Diagram (XZ Plane)")
        self.set_font("Helvetica", "", 8)
        self.set_text_color(80, 80, 80)
        self.cell(0, 4, "Z = spindle axis (horizontal)   X = radial distance from center (vertical)", ln=True)
        self.ln(4)

        center_x = params.get("mandrel_pos_x_offset", 0.0)

        # Build per-path color index (same operation = same color)
        operations = params.get("operations", [])
        path_colors = []
        op_color_idx = 0
        for op in operations:
            if not op.get("enabled", True):
                continue
            is_cb = op.get("type", "roughing") in ("cutting", "bending")
            count = 1 if is_cb else int(op.get("count", 1))
            has_back = op_builds_back_pass(op)
            for _ in range(count):
                path_colors.append(op_color_idx)
                if has_back:
                    path_colors.append(op_color_idx)
            op_color_idx += 1
        if len(path_colors) != len(valid_paths):
            path_colors = None  # fallback: color by index

        # Passes-only bounding box
        all_pts = np.vstack(valid_paths)
        xs, zs = all_pts[:, 0], all_pts[:, 2]
        px_min, px_max = float(xs.min()), float(xs.max())
        pz_min, pz_max = float(zs.min()), float(zs.max())

        draw_h = 110.0

        # Close view (passes only). The old "General View" (full mandrel) was
        # dropped (user 2026-07-23) — the passes view is the useful one; it gets
        # the extra height freed up.
        self._draw_diagram(
            "Passes (XZ)", valid_paths,
            px_min, px_max, pz_min, pz_max,
            draw_h, center_x, mandrel_mgr,
            path_colors=path_colors,
        )
        self.ln(6)

        # --- Stats line ---
        self.set_font("Helvetica", "", 7)
        self.set_text_color(80, 80, 80)
        self.cell(0, 3,
            f"Passes: {len(valid_paths)}   "
            f"Z: {pz_min:.1f} to {pz_max:.1f} mm   "
            f"X: {px_min:.1f} to {px_max:.1f} mm"
        )
