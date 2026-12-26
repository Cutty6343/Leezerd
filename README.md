# Leezerd, a laser-cut box workbench for FreeCAD

<img src="icones/atelier.svg" width="120" alt="Leezerd">

Parametric finger-joint boxes for laser cutting: assembled 3D view, flat layout
of the parts, export to SVG, DXF or Bambu Suite. Inspired by MakerWorld's
"Laser Box Maker", adapted to **glued** boxes.

I liked the original software, but I wanted many more options, for example a hinged lid
without the ears that prevent the boxes from being stacked.

Leezerd is an independent project, not affiliated with or endorsed by Bambu Lab
or MakerWorld. Bambu Suite and MakerWorld are names of their respective owners.

**Safety**: safety when using machines and/or lasers is the sole responsibility of the
operator. Always follow the safety instructions of the machine. This software is provided
as is, without any promise of performance whatsoever.

<img src="images/coffret-ouvert.jpg" width="480" alt="Two-part case, open, with its hinges and blocks; a ruler shows the scale">

*A two-part case made with Leezerd, cut and assembled by Cutty6343.*

*Français : voir LISEZMOI.md.*

Developed with FreeCAD 26.3. Also tried on versions 0.19 (Windows and Linux), 0.21, 1.0
and 1.1 (Linux);
the hinged case in Assembly needs 1.0 or later.

## Installation

**With the FreeCAD Addon Manager**:

1. Open the FreeCAD preferences, **Addon Manager** page.
2. Under custom repositories, add `https://github.com/Cutty6343/Leezerd`, branch `main`.
3. Open the Addon Manager (Tools menu), search for **Leezerd**, install it, then restart
   FreeCAD.

**By hand** (the only way with FreeCAD 0.19): on the GitHub page, use **Code** > **Download ZIP**. Type
`App.getUserAppDataDir()` in the FreeCAD Python console to find its folder, and unzip the file
into the `Mod` subfolder (create it if needed). Rename the `Leezerd-main` folder to `Leezerd`, so
that you get `Mod/Leezerd/InitGui.py`. Restart FreeCAD.

A problem or an idea: [report it on GitHub](https://github.com/Cutty6343/Leezerd/issues), with
your FreeCAD version and the error message.

## Getting started

1. Restart FreeCAD, then choose the **Leezerd** workbench in the list.
2. **New box** (open, hinged lid, sliding lid or two parts): the box appears in
   3D. You can change its style later with the Style property. All settings are
   in the property editor (Data tab).
3. **Lay flat**: the parts are laid out next to the box, kerf included. They
   update when you change the box.
4. **Export DXF / SVG / LAC**: choose `.svg`, `.dxf` or **Bambu Suite (`.lac`)** in the
   file dialog. Cut lines are red, in mm.

   The `.lac` file opens directly in Bambu Suite with every part set to cut. An
   engraved part is grouped with its grooves, pockets or lines, so everything
   moves together. Bambu does not document this format: the workbench copies the
   machine, material and cutting settings of your most recent Bambu Suite
   project that contains a laser cut (its path and material are shown in the
   report view), so you need at least one. Change the material in Bambu Suite if
   needed. If a Bambu Suite update breaks this format, SVG remains the fallback.
5. **Test piece for fit / pockets / grooves**: cut it once per material (see
   below).

## Language

Leezerd follows the FreeCAD language: French, otherwise English. To force one,
use the Leezerd menu > **Langue / Language…**, then restart FreeCAD. A box saved
in one language opens in the other without any change.

## Your own settings and materials

Nothing has to be changed in the code:

- **Save as default** (toolbar): the settings of the selected box become those
  of every new box and of the test piece. "Restore original defaults" (menu)
  forgets them.
- **Save material…**: keeps the real thickness, kerf, clearances and chamfers of
  the selected box under a name (e.g. "Poplar 4 mm"). Choosing this name in the
  **Material** property of a box then copies these values. "Delete a material…"
  (menu) removes one.

They are stored in the FreeCAD preferences (user.cfg, group Mod/BoiteLaser), so
updating the workbench does not erase them.

## Settings

| Group | Property | Purpose |
|---|---|---|
| Dimensions | Size Type | **Outer** (overall size, lid included) or **Inner** (usable space; the thicknesses are added) |
| Dimensions | Length, Width, Height | Depending on Size Type |
| Dimensions | Inner Size, Outer Size | Both sizes, calculated; also shown in the title of the export window |
| Dimensions | Thickness | 0.1 to 10 mm |
| Dimensions | Bottom Thickness, Lid Thickness | 0 = same as the walls; otherwise the thickness of the bottom, and of the lid or top, cut from another sheet |
| Style | Style | **Open**, **Hinged lid**, **Sliding lid** or **Two parts** (a bottom and a top) |
| Style | Bottom Position | Flush (default, open slots), Raised ½ thickness or Raised 1 thickness (closed mortises, stronger) |
| Finger joints | Finger Width | Target width of a finger (10.5 mm by default) |
| Finger joints | Fingers Along Length / Width / Height | Forced number of fingers; 0 = automatic |
| Finger joints | Chamfer | Lead-in chamfer on the corners of the finger tips (0.4 mm by default; 0 = none) |
| Fit | Material | Saved material; choosing it copies its settings |
| Fit | Fit | Tight −0.05 · Standard 0 · **Glued +0.05** · Loose +0.10 mm |
| Fit | Clearance | Slot minus finger, in mm (changing it switches Fit to "Custom") |
| Fit | Kerf | Width of the laser cut (0.35 mm by default, measured on a 40 W laser in 3.6 mm plywood). Each object has its own value, applied to the flat layout |
| Fit | Bottom Kerf, Lid Kerf | 0 = same as Kerf; otherwise cut width in the sheet of the bottom or lid |
| Sliding lid | Slide Type | **Glued strips** on the sides, or **Engraved grooves** in the sides |
| Sliding lid | Groove Depth, Groove Bottom Clearance | Grooves: depth (0 = 40% of the thickness); gap between the lid and the bottom of each groove (0.5 mm) |
| Sliding lid | Strip Height | Height of wood above the lid: strips, or band above the grooves (5 mm) |
| Sliding lid | Slide Clearance | Clearance above the lid and, with strips, on each side (0.3 mm) |
| Sliding lid | Lid Chamfer | Lead-in chamfer on the two back corners of the lid (0.5 mm; 0 = none) |
| Sliding lid | Lid Grip, Grip Diameter | Engraved thumb recess, Hole or None; 14 mm diameter |
| Two parts | Top Height | Outer height of the top; 0 = a third, or more if the fingers or the hardware need it. The bottom takes the rest (shown in Top And Bottom Heights) |
| Two parts | Assembly | **Inner rim**, **Outer hinges** or **Hinges and rim** |
| Two parts | Rim Overhang, Rim Depth | How far the rim sticks out of the bottom part (0 = automatic: 5 mm, less with hardware) and goes down into it (0 = to the floor) |
| Two parts | Hinge Position, Hinge Hole Spacing, Hinge Hole Distance | From the side of the box to the middle of the hinge (0 = a quarter of the length); between the two holes of a leaf; from the seam to the holes |
| Two parts | Clasp, Clasp Top / Bottom Hole Spacing, Clasp Top / Bottom Hole Distance | Clasp holes, set separately for the top and bottom (spacing 0 = a single hole) |
| Two parts | Hardware Hole Diameter, Hardware Blocks | Pilot holes for the screws (1.5 mm); blocks to glue behind the hardware |
| Hinged lid | Lid Clearance | Clearance around the lid and the hinge axle |
| Hinged lid | Tab Width | 0 = auto (length / 3); value used in Info > Tab Width Used |
| Hinged lid | Tab Fit | **Tight** (−0.20 mm, the lid stays closed by itself) or **Loose** (+0.30 mm, for a magnet) |
| Hinged lid | Tab Clearance | Notch minus tab in mm (changing it switches Tab Fit to "Custom") |
| Hinged lid | Tab Overhang | How far the tab sticks out of the front, for opening |
| Hinged lid | Notch Chamfer | Lead-in chamfer on the top corners of the notch (0.5 mm; 0 = none) |
| Hinged lid | Hinge Type | **Ears** (square axle in ears on the sides), **Screws** (a screw goes through each side into the edge of the lid) or **Bar** (square axle glued under the lid, stackable boxes) |
| Hinged lid | Screw Hole Diameter | Screw hinge: clearance hole in the sides (2.8 mm for a 2.6 self-tapping screw) |
| Hinged lid | Bar Clearance | Bar hinge: gap between the bar and the top of the back panel (0.5 mm); larger = opens wider |
| Hinged lid | Magnets | None, 5 × 1, 6 × 2 or Custom: two pockets engraved under the lid, at the front corners |
| Hinged lid | Magnet Diameter, Magnet Thickness | Size of the magnet (changing them switches Magnets to "Custom") |
| Hinged lid | Magnet Clearance | Pocket diameter minus magnet diameter (0.1 mm) |
| Hinged lid | Magnet Front Distance, Magnet Side Distance | From the front edge (1 mm) and side edge (5 mm) of the lid to the pocket |
| Laser pockets | Pocket Power, Pocket Speed, Pocket Passes | Laser settings of the magnet pockets and thumb recess (%, mm/s, passes), written to the .lac file; 0 = material setting in Bambu Suite |
| Laser pockets | Groove Power, Groove Speed, Groove Passes | The same for the slide grooves; 0 = same as the pockets |

The **Status** field (Info group) shows a message when the dimensions do not
work together. The Hinged lid, Sliding lid, Two parts and Laser pockets groups
only appear for the styles that use them.

In Python and in saved files, properties keep their original French names (for
example `HauteurHaut` for Top Height); the tooltip of each property shows it.

## Bottom or top of another thickness

As soon as a thickness (or kerf) differs, the flat layout separates the sheets
and the export writes one file per sheet, for example `Box_walls_3.6mm.lac` and
`Box_bottom_5mm.lac`. Choose the right material for each one in Bambu Suite: the
workbench always copies the one of your last project.

## Sliding lid

The lid slides towards the front, between two strips glued at the top of each
side: one flush with the top, the other just below the lid. The front panel
stops below the lid to let it out. The inner dimensions are measured **between
the strips**; below them, the box is wider by two thicknesses.

Assembly: glue the box, then the lower strips level with the top of the front
panel, from the inside of the front to the back. Lay the lid on them with a
paper shim on top, then glue the upper strips flush with the top of the sides.
Take the lid out before the glue sets.

**Engraved grooves**: no strips, the lid slides in two grooves engraved on the
inner face of the sides, as in old pencil boxes. These two parts are laid out
inner face up: do not flip them before engraving.

> **Beware of thin sheets.** A groove removes 40% of the thickness. Below 5 mm,
> too little wood is left: the side may break or be cut through. Prefer glued
> strips in that case. The Status field reminds you of this.

The depth depends on the wood and the number of passes: try it on the test
piece, then enter the measured depth in Groove Depth and the passes in Groove
Passes.

The thumb recess is a filled engraving: set its depth (about 1 mm) with Pocket
Power, Pocket Speed and Pocket Passes.

## Two-part box

**Inner rim**: four strips glued against the walls of the bottom part stick out
and guide the top. They go down to the floor, so they position themselves. As
the top and bottom are aligned, the part that sticks out exactly touches the
walls of the top: **sand it lightly** on the outside so that the top slides on.
The inner dimensions are measured inside the rim.

**Outer hinges**: the pilot holes of two hinges (back) and a clasp (front) are
cut by the laser. Measure your hardware first: the default values suit small
16 × 13.5 mm hinges and a small hook clasp, both common in antique brass. The
blocks are glued inside, against the seam, behind each piece of hardware. The
screws supplied with this hardware (8.2 mm including the head) suit 3.6 mm wood:
once driven in, they stop flush with the block.

<img src="images/coffret-charnieres.jpg" width="380" alt="Two-part case seen from the back, with its two antique brass hinges">
<img src="images/coffret-fermoir.jpg" width="380" alt="The same case seen from the front, with its clasp">

*The same case, closed: hinges at the back, clasp at the front.*

**Seeing the hardware**: select the box, then click **Assembled case with
hardware**. The bottom and top appear with their hinges, clasp and screws, in
place of the box. The **Opening** angle of the top (0 to 180°) opens it. The holes
follow the dimensions of the box; the shape of the hardware is simplified, and
none of this is sent to the laser.

**Hinged case in Assembly** creates a FreeCAD assembly: the bottom is fixed, the
top turns on its hinges. Activate the assembly with a double click in the tree,
then drag the top with the mouse. It stops when closed (0°) and when folded back
against the rear wall (-180°); change these limits in the hinge joint. In an
existing assembly, insert the two objects of the assembled case and connect them
with a Revolute joint between two hinge knuckles that touch.

## Hinged lid

The four walls rise to the full height. The lid sits between them, flush with
the top. Its back strip (thickness × thickness) sticks out on each side and turns
in a round hole cut in a small ear of the sides. At the front, a tab rests in a
notch of the front panel and sticks out a little to serve as a grip. The lid
opens to about 120°.

Assembly: insert both ends of the axle into the holes of the sides **before**
gluing the front and back.

**Screw hinge**: no ears. Each side has a hole for a screw (for example a 2.6 mm
self-tapping screw). The laser cannot drill the edge of the lid: an engraved line
(blue in the exports, "engraving" in the .lac) on top of the lid, at each side
edge, marks where to drill the pilot hole by hand, in the middle of the
thickness (about 2 mm for a 2.6 screw). With a thin sheet, little wood is left
above this hole: the Status field tells you.

**Bar hinge**: nothing sticks out of the top, so the boxes can be stacked. A
square bar (thickness × thickness, as long as the box) turns in a round hole on
each side, just below the lid, which is glued onto it. The back panel is lowered
by two thicknesses plus Bar Clearance to let the lid through: when closed, the
gap is hidden by the bar and the edge of the lid. The lid opens slightly beyond
90° and leans on the back panel. To open it further, file a chamfer on the upper
outer edge of this panel, or increase Bar Clearance.
Assembly: glue the box, insert the bar through a hole in one side, then glue the
lid onto it, back edge flush with the bar, without getting glue in the holes.

**Magnets**: the pockets are filled engravings (black circles in the SVG, POCHE
layer in the DXF, filled engraving in the .lac). Their depth depends on power,
speed and number of passes: with the .lac file these come from the box (Pocket
Power, Pocket Speed, Pocket Passes); with SVG or DXF, set them in the laser
software. Tune them on the test piece, then keep them with "Save material…". The
engraved face of the lid goes on the inside: just flip it, the lid is
symmetrical.

## Assembly tips

- Enter the **measured** thickness of the sheet ("4 mm" plywood is often
  3.6 mm), otherwise the fingers stick out or sit too deep.
- Before fitting the parts, **lightly file the edges of the finger tips** across
  the thickness: the laser cuts square, and the first ply tends to chip if you
  force it.

## Test piece for fit / pockets / grooves

A finger of exact width, and a bar with 5 slots, from tightest to loosest, marked
with 1 to 5 small holes. By default:

| Holes | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Clearance (mm) | −0.10 | −0.05 | 0.00 | +0.05 | +0.10 |

A third part has magnet pockets: one row per diameter (Magnet Diameters, 5 and
6 mm), one pocket per clearance (Magnet Clearances, 0, +0.1 and +0.2 mm starting
from the small hole). Use it to choose **Magnet Clearance** and to set the
engraving depth: Pocket Powers gives one power per column (e.g. 80, 90, 100);
Pocket Speed and Pocket Passes apply to all pockets.

A fourth part has three slide grooves, starting from the small hole: clearances
of 0.2, 0.3 and 0.4 mm (Groove Clearances), in 2, 3 and 4 passes (Groove Passes
List, .lac only). Slide the edge of an offcut of the lid sheet into them to
choose **Slide Clearance**, and measure the depths with a caliper. Empty Groove
Clearances to leave this part out.

The exact list is shown in the **Markings** property of the test piece. Settings:
First Clearance (slot no. 1), Clearance Step, Number Of Slots, Kerf.

Cut it with the same kerf as the box, try the finger in each slot, then enter the
clearance of the best slot in the box (for gluing: the one where the finger goes
in by hand without forcing or wobbling). If all of them are too loose, the real
laser cut is wider than the kerf entered: increasing **Kerf** tightens everything
by the same amount.

## Credits

- Concept, design choices, measurements and test cuts: **Cutty6343**.
- Full disclosure: the code, translations, logo and most of this guide were written by
  **Claude** (Opus 5.6, Anthropic), directed by Cutty6343.
- The geometry was checked with automated tests, and some of the boxes were
  actually cut and assembled. Always try a new setting on scrap wood first.

## License

Leezerd is free software, licensed under the **GNU LGPL 2.1 or later**, like FreeCAD (full
text in `LICENSE`). Anyone may use, modify and share it; a modified version that you
distribute must stay under this license, with its source code. Boxes made with Leezerd
are not subject to any condition.

## Files

- `boitelaser_core.py`: geometry (no user interface)
- `boitelaser_objets.py`: parametric objects
- `boitelaser_export.py`: SVG, DXF (R12) and Bambu Suite export
- `boitelaser_commandes.py`, `InitGui.py`: toolbar and menu
- `boitelaser_prefs.py`: defaults and materials
- `boitelaser_langue.py`, `traductions/`: languages. To translate, fill in a
  column of `traductions/textes.csv`, then run `outils/textes.py`
