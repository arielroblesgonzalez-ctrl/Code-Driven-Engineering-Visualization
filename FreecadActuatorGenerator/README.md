# Code-Driven Engineering Visualization — Phase 1

Parametric linear actuator generator for FreeCAD, written in Python.
Regenerate the entire mechanism by editing values in `PARAMS` and re-running the script.

**File needed:** `freecad_actuator_generator.py`

---

## Requirements

- [FreeCAD](https://www.freecad.org/downloads.php) 0.20 or newer (Windows installer, or Linux AppImage)
- No extra Python packages — the script only uses FreeCAD's built-in `Part` and `Mesh` modules

---

## Windows

1. **Install FreeCAD**
   Download the Windows installer from freecad.org and run it like any normal `.exe`.

2. **Save the script**
   Put `freecad_actuator_generator.py` somewhere easy to find, e.g.
   `C:\Users\YOUR_USERNAME\Documents\CDE-Project\`

3. **Open FreeCAD**
   Launch it from the Start Menu / desktop shortcut.

4. **Open the Python console**
   Menu: `View > Panels > Python console`
   A small terminal appears at the bottom of the window.

5. **Run the script**
   In the Python console, type (adjust the path to where you saved the file):
   ```python
   exec(open(r"C:\Users\YOUR_USERNAME\Documents\CDE-Project\freecad_actuator_generator.py").read())
   ```
   The `r` before the quotes avoids issues with backslashes — keep it.

6. **Check the model**
   The mechanism should appear in the 3D view. If you see nothing, click
   `View > Fit all` (or the "house" icon) to re-center the camera.

7. **Find the exported files**
   The script creates:
   `C:\Users\YOUR_USERNAME\cde_actuator_output\linear_actuator.step`
   `C:\Users\YOUR_USERNAME\cde_actuator_output\linear_actuator.stl`

---

## Linux (AppImage — e.g. Linux Mint, Ubuntu)

1. **Make the AppImage executable**
   Right-click the file `FreeCAD_*.AppImage` → Properties → Permissions tab →
   check "Allow executing file as program".
   Or from a terminal:
   ```bash
   chmod +x FreeCAD_*.AppImage
   ```

2. **If it won't launch — missing FUSE**
   Some newer Linux Mint / Ubuntu builds don't ship FUSE by default, which
   AppImages need:
   ```bash
   sudo apt install libfuse2
   # on newer Ubuntu 24.04-based systems, try instead:
   sudo apt install libfuse2t64
   ```

3. **Open FreeCAD**
   Double-click the AppImage, or run it from a terminal to see any errors live:
   ```bash
   ./FreeCAD_*.AppImage
   ```

4. **Open the Python console**
   Same as Windows: `View > Panels > Python console`

5. **Save the script**
   Put `freecad_actuator_generator.py` somewhere like:
   `/home/YOUR_USERNAME/CDE-Project/`

6. **Run the script**
   In the Python console:
   ```python
   exec(open("/home/YOUR_USERNAME/CDE-Project/freecad_actuator_generator.py").read())
   ```

7. **Check the model**
   Same as Windows — use `View > Fit all` if the mechanism isn't visible.

8. **Find the exported files**
   `/home/YOUR_USERNAME/cde_actuator_output/linear_actuator.step`
   `/home/YOUR_USERNAME/cde_actuator_output/linear_actuator.stl`

---

## Linux (native package install, e.g. via apt/snap)

Same as the AppImage steps above, minus steps 1–3 (no permissions or FUSE
needed) — just launch FreeCAD from your application menu and go straight to
step 4.

---

## Regenerating with different dimensions

Instead of re-running the whole file, you can call the build function
directly from the Python console with new values:

```python
document, parts, used_params, carriage_x = build_actuator(
    params={"rail_length": 500, "stroke": 300},
    carriage_position=0.6
)
export_model(document, parts)
```

Any key from `PARAMS` at the top of the script can be overridden this way.

---

## Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `exec(open(...))` gives a path error | Wrong slash direction or missing `r` prefix on Windows | Use `r"C:\path\to\file.py"` or forward slashes `C:/path/to/file.py` |
| AppImage does nothing on double-click | Missing execute permission or FUSE | See Linux steps 1–2 above |
| 3D view is empty after running | Camera not centered on new geometry | `View > Fit all` |
| `ModuleNotFoundError: No module named 'Mesh'` | Rare FreeCAD build variation | Comment out the STL export block; STEP export still works |

---

## Next step

Once `linear_actuator.step` / `.stl` export successfully, we move to Phase 3:
a Python script to import the geometry into Blender, build materials,
lighting, camera, and animate the carriage + lead screw rotation.
