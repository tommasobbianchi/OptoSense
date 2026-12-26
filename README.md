# OptoSens

Contactless filament presence sensor for any FDM printer
, built around a generic LM393 slotted optical module ("MH-Sensor-Series", 5 mm fork). It plugs into
the stock filament-sensor port (JST-XH 3-pin, `PE9`). tested extensively on Klipper on ir3v2 and sv08


The filament runs inside a continuous clear PTFE 4x2 tube. A printed **cartridge**
sits in the fork and lets the IR beam through a 0.2 mm slit placed 0.4 mm above the
filament axis. This is what makes clear and white filament detectable: with the bare
tube in the fork they were not.

Status (2026-12-13): working on the bench and mounted on the SV08 near the splitter.

## Files

| File | What | Print orientation |
|---|---|---|
| `cad/case_v8.stl` | Case, v8 (takes the cartridge) | as exported: logo face on the bed |
| `cad/case_v8_logo_fill.stl` | 0.4 mm logo inlay for the case, second colour | same origin as the case |
| `cad/lid_v7g.stl` | Lid (unchanged since v7g) | as exported: logo face on the bed |
| `cad/lid_v7g_logo_fill.stl` | 0.4 mm logo inlay for the lid, second colour | same origin as the lid |
| `cad/cartridge_v12_slit0.2_standing.stl` | Cartridge v12, slit 0.2 (two notches) | as exported: standing, tall rear end on the bed |
| `cad/cartridge_v12_slit0.2.step` | Same cartridge, B-rep, case coordinates | - |
| `cad/reference/lm393.step` | Third-party model of the sensor module, reference only | - |
| `scripts/cartridge_v12.py` | Parametric generator of the cartridge (OCP) | - |

There is one cartridge on purpose. Earlier ones (v8 funnel, v9, v10, v11 and the
v12 0.3 slit) are not in this repository.

## Bill of materials

| Qty | Part | Notes |
|---|---|---|
| 1 | LM393 slotted optical sensor module | "MH-Sensor-Series", 5 mm fork, right-angle 4-pin header (A0 D0 GND VCC), M3 hole, board about 31 x 14 mm |
| 1 | JST-XH 3-pin header, straight (B3B-XH-A) | 2.5 mm pitch. Measured body 10.1 x 6.23 mm: the cradle is cut for it |
| 3 | Dupont leads, female on one end | 2.54 mm. Female end on the module pins, other end stripped and soldered to the JST header. Keep them short and straight |
| 4 | M3 heat-set inserts | Pockets are 4.2 mm wide and 6 mm deep: insert length 6 mm or less |
| 4 | M3x8 socket head cap screws (DIN 912) | Head recess in the lid 6.2 x 3.2 mm |
| 1 | Clear PTFE tube 4x2 mm | One piece through case and cartridge |
| - | Printed parts | Case, lid, cartridge, two logo inlays (see Files) |
| - | Black heat-shrink sleeving, optional | For the tube ends outside the case |

The cable to the printer is the stock SV08 filament sensor cable (XHP-3 plug).

## Printing

- Case black, lid grey. The case must be opaque: the sensor works in infrared.
- Case and lid: logo face down. Load each body together with its `_logo_fill` part
  (same origin) and give the fill another filament. The fill occupies the first
  0.4 mm and ends flush.
- Cartridge: standing, tall rear end on the bed, 0.4 nozzle, 0.2 mm layers,
  0.42 mm line width. Sliced this way the slit comes out at exactly 0.2 mm. Do not
  print it lying down.

## Assembly

1. Press the four M3 inserts into the case.
2. Wire the module to the JST header as in the Wiring guide.
3. Seat the module in the case: the pin goes through the PCB hole and the fork
   rests on its supports.
4. Drop the cartridge into the fork from the lid side. The two notches identify
   the 0.2 slit.
5. Snap the JST header into its cradle from the lid side.
6. Push the PTFE tube through the case and the cartridge (4.4 mm bore) in one piece.
7. Close the lid with the four M3x8 screws.
8. Cover the tube ends outside the case with black sleeving if ambient light
   reaches the sensor: clear PTFE acts as a light guide.

## Wiring guide

The module has four pins, the printer port has three. `A0` is not used.

| LM393 module pin | JST-XH pin | SV08 port | Function |
|---|---|---|---|
| `VCC` | 1 | V | Supply, 3.3 V measured on the port |
| `GND` | 2 | G | Ground |
| `D0` | 3 | S (`PE9`) | Digital output: high with filament present |
| `A0` | - | - | Leave unconnected |

Pin numbering of the JST: look at the plug on the cable with the latches up and
the wires towards you. Pin 1 is on the left. Read the pin names on the module
silkscreen, do not go by wire colour.

Steps:

1. Before soldering, measure the printer port with a multimeter, printer on:
   find ground (continuity to a known GND), then the pin that reads 3.3 V against
   it. The remaining pin is the signal. The pin order in the table comes from the
   project notes and was not checked against a Sovol document.
2. Cut three dupont leads short: the JST sits in line right behind the module
   pins, so the wires run straight and never loop inside the case.
3. Solder the stripped ends to the three JST header pins following the table.
   The lid has pockets for solder joints protruding up to 2 mm.
4. Push the female ends on `VCC`, `GND` and `D0` of the module.
5. Seat module and header in the case (see Assembly), close the lid.
6. Plug the SV08 sensor cable into the JST. With the printer on, run
   `QUERY_FILAMENT_SENSOR SENSOR=filament_sensor` with the tube empty and with
   filament inside: the state must change.

Notes:

- The module also accepts 5 V, but then `D0` swings to 5 V on a 3.3 V MCU pin.
  On this printer the port supplies 3.3 V, so no series resistor is needed.
- If the state reads inverted, use `!PE9` in Klipper instead of rewiring.

## Klipper

Section in use on the working printer (config snapshot of 2026-12-13):

```ini
[filament_switch_sensor filament_sensor]
pause_on_runout: False
event_delay: 3.0
pause_delay: 0.5
switch_pin: PE9
```

Check with `QUERY_FILAMENT_SENSOR SENSOR=filament_sensor`. If the state reads
inverted, use `!PE9`. On this printer the sensor is not used for runout: the ACE
load and park macros read it (`JW_MOVE_UNTIL ... SENSOR=filament_sensor`,
`ACE_PUSHTOPARK`, `ACE_PULLTOPARK`).

## Calibration

Turn the module trimmer until `QUERY_FILAMENT_SENSOR` switches reliably between the
empty tube and the tube with filament. Test with the worst case you print: clear
and white.

## Regenerating the cartridge

```
python scripts/cartridge_v12.py            # writes build/ : STEP + standing STL, slit 0.2
python scripts/cartridge_v12.py build 0.3  # another slit height
```

Needs `cadquery-ocp`. The script first rebuilds the 0.4 slit body and checks its
volume against the bench-proven Orca CAD part (472.5 mm3). Its output for 0.2 is
identical to the files in `cad/`.

## Geometry

- Case 32 x 79.3 x 18.8 mm, lid 5.6 mm. Lid on the bottom with a perimeter tongue
  that seals light and centres it.
- Filament line: straight, 5.9 degrees to the PCB, 7.95 mm above the PCB bottom at
  the beam.
- Cartridge 6.4 x 17.25 x 8.2 mm, through bore 4.4 mm, flat bore sides in the fork
  zone (walls 0.43 mm), slit 0.2 mm centred 0.4 mm above the filament axis.
- Logo: recessed rectangle 16.06 x 67.87 mm, 0.4 mm deep, letters flush.

## How it got here

| Version | Change | Outcome |
|---|---|---|
| v6 | First case: tube in an S curve through the fork | Printed. The double curve blocked the tube |
| v7 | Straight tube path, 4.6 mm bore, JST cradle fitted to calliper measures, box +7 mm, logo inlays (v7g) | Printed. Clear and white filament not detected through the tube |
| slit tests | Bench pieces with slits 0.4 to 1.2 at several heights | 0.8 slit, 0.4 above the axis, works without tube |
| v8 | Cartridge inside the case, funnel type, tube split in two | Jams at the tube joint |
| v9, v10 | Through-tube cartridges, bores 4.2 to 4.6 | 4.4 slides. Side walls too thin, slit came out about 2 mm |
| v11 | Printable walls, slits 0.4 to 1.2 | 0.4 works |
| v12 | Slits 0.2 and 0.3 | 0.2 works ("like a charm"): the part in this repository |

## What was checked for this repository (2026-12-15)

- Cartridge: slit edges measured on the mesh at 0.30 and 0.50 mm above the filament
  axis, so 0.2 mm high. STEP is a valid single solid, 471.79 mm3. The STL is closed.
- Case and lid: closed meshes, same 32 x 79.3 footprint. Each logo fill fits its
  pocket with no overlap and no gap (3000 probe points each).
- The case mesh is the same as `case_v8_print.stl` and as the Orca CAD project of
  2026-12-12.

Not checked: no part was reprinted from these exact files, and the sensor was not
tested in-line on the printer with transparent filament.

## Not included

- The Orca CAD projects (`OptoSensor_case_v8.3mf` and earlier). They still contain
  the old v8 cartridge bodies, and the v8 print plate pairs the case with the
  outdated v7f logo fill, which does not match its pocket. They stay in
  `~/projects/OptoSens/cad` on nativedev and in `~/Documents/CAD/OptoSensor_filament`
  on behemoth.
- A STEP of the case: the only export (`case_v8_cartridge.step`) fails the solid
  validity check.
