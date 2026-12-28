# СПУРВ.0347 — source-only, formed cover with a closed-end longitudinal raised rib

Civilian educational geometry, not an actual aviation/vehicle interior design or furniture certification. No CAD built, no PDF, no new corpus count. All values in requirements.json are authorial nominal definitions, not derived or validated from STEP.

## Distinctness vs existing actual 298

- 0275: integrated semicircular bridge with real windows. 0347 is closed sheet under/around a finite capsule rib (no through windows and no bridge over cutouts), opposed open flanges of different widths.
- 0277: independently formed tongue/open zones. Here smooth closed endcaps and no cut/slit/free tongue.
- 0297: open return edges with one longitudinal interruption; both 0347 flanges are continuous simple 90° downward bends and have unequal tangent-to-free-edge lengths, plus separate fully formed finite rib inside.
- 0298: three incomplete side walls at different heights with separate corner openings. Here exactly two opposite full-length edges and a localized central rib which is not a wall.
- 0299: separate circular and oblong open collars enclosing actual through apertures. Here real capsule-shaped convex/concave transition pairs with a closed crown, continuous sheet through the footprint and no aperture.
- 0355: polymer route not assigned; don't infer resin, molding, inserts or bosses from ridge shape.

## Planned geometry and independent analytical witness

One base midsurface x 0..150, y 0..90 at z=0. t=2 normal thickness, not vertical projection. Left and right downward 90° open flanges differ in mid-radius R4/R6 and straight tangent-length 12/20. Inner/outer physical radii 3/5 and 5/7. No return folds or false closure across free edges.

Raised rib separate from folds: a 70mm center segment with two genuine semicircular endcaps, crown capsule radius 5 at z6, quarter convex and concave mid-profile radius3 and outer footprint radius11. Offset ±1 along true unit normal. Two blended quarter-arcs meet tangentially at d8,z3. Endcap definition uses revolution of profile around each endpoint, not axial extrapolation, Boolean slot or rectangular ending. Normal offset should yield radius pair 2 and 4 and corresponding toroidal/cylindrical surfaces; if kernel cannot create the exact valid solid, stop and revise source, not tessellated substitute.

Area formula for straight center length L=70, a=5, r=3, outer=a+2r:
- footprint 2L(a+2r)+π(a+2r)^2;
- crown 2La+πa²;
- transition area in straight region 2L·πr; ends together 2π·πr(a+r), using symmetry of d along two quarter arcs.
- total midsurface area 150×90−footprint+crown+transitions+150[π(4+6)/2+12+20] = 21307.81152120773 mm².
- Under exact regular symmetric offsets and normal boundary trims, signed total Gaussian curvature integral of the compact bump is zero (planar outer boundary), folds cylindrical K=0. Therefore candidate V=tA=42615.62304241546 mm³. Validate actual by independent integration and OCCT solid, not only volume comparison; this is NOT flat blank area/mass or process calculation.

Measure actually imported one manifold solid; detect all analytic planes, cylinder pairs, torus center axes/major/minor radii, adjacent tangent shared edges. At 3+ interior axial stations sample normal thickness of base/flanges, arc angles and radius pairs. At the rib use independent normal ray intersections for curved planes, at least 3 longitudinal positions along barrel and cap radius stations in each of both endcaps, sample both sides of tangent transitions without exact corner singularities. Require two actual boundaries exactly 2mm apart on the local normal, material midpoint, void just outside. Check projections of finite footprint plus terminal region, closed material on crown and continuous material at base connections. Distinguish vertical, radial and actual normal thickness; no bbox-only or face-count-only acceptance. Require positive clearance between outer bump and bends, no through aperture, only expected outer shell edge boundaries.

## Drawing plan / primary references

- [ГОСТ 2.305-2008 (Росстандарт)](https://protect.gost.ru/gost/details/cbeccb9a-67df-45fa-9c67-c391a43bbbc9) — views/full cuts/removed sections distinguished, actual geometry behind cut if full section. [Изменение №0](https://protect.gost.ru/gost/changesdetails/bdf6e504-1c83-4cd8-9768-63d6397766d7) indicates replacement effective 01.10.2027, not mixed into current 2026 snapshot.
- [ГОСТ 2.307-2011](https://protect.gost.ru/gost/details/62de9da6-e1a7-4023-955e-7dd9777eaab6) — dimensions and deviations, [transition notice](https://protect.gost.ru/gost/changesdetails/248bd8ed-e9d8-49ba-a269-06eddedeaf54) likewise 01.10.2027. Dimension physical surfaces/radii, true normal thickness; internal reference mid-surface geometry not a visible CAD edge. Avoid redundant radius pairs or closed chains, distinguish reference from working dimensions and explicitly source role. Width tangent-to-edge clearly located rather than substituting total height including bend.
- [ГОСТ Р 2.109-2023](https://protect.gost.ru/gost/details/b88d9f1e-79f8-43ec-ba93-23fb5696d1bb) — actual drawing prerequisites. Material missing: documented blocker, do not pretend complete production KД.
- [ASCON v25 neutral layer formula](https://help.ascon.ru/KOMPAS/25/ru-RU/779_92_4_1_opredelenie_dliny_ra.html) — neutral layer coefficient K needs explicit input, not automatically 0.5. Geometric mid-surface here isn't neutral layer for manufacturing. Embossed finite 3D rib not a simple developable cylindrical bend; no arbitrary flat pattern, bend allowance/strain/blank sequence.
- ГОСТ 2.303-68, 2.304-81, 2.306-68, Р2.104-2023 for lines/font/hatching/title form1; edition gate and exact SVG/PDF ink tests at implementation.

Candidate A2/A1 physical layout based on actual density, one formed-state sheet. Plan with true finite capsule footprint; front/side as required to show flange heights and open free edges. Three real cuts x20 (no rib), x75 (base/rib/folds), y45 (both endcaps); choose full cut vs removed section based on visible rear geometry and label appropriately. Do not copy transverse cut contour into full cut with no rear contours. Enlarge one true rounded blend and one flange if necessary for radii/thickness; place dimensions on their own cut using true normals, crown height/location, length between center axes, endcap radius and flange straight heights. No unsupported flat pattern view, no bend lines fabricated as part of geometry, no guessed tolerances/Ra/material. Form1 accurate, field9 and material pending; field26 and all graphics independently checked. No production authorization.

## Negatives to implement

- Both flange widths exchanged (identical total if R radii left same), mirrored unequal flange order, equal area with altered R/straight compensation, unintended return fold or interruption.
- Pair radius2/4 replaced by geometrically incorrect same nominal mean, thickness2 only vertical not true normal, one rib normal thickness wrong but compensate volume on flat flange, tangent discontinuity, noncoincident/offset cylinder axis, endcap same volume displaced/shortened on one side, cap fillet replaced by horizontal faceted boolean.
- Crown cut through into slit/open collar, added solid boss instead of formed thin rib, missing endcap, crest connected to flange by narrow bridge, nominal solid count changes, invalid offset self-intersection. A same-volume mutation along crown vs underbody must be rejected by local ray probes.
- Wrong actual section plane or arrow, full cut missing rear contour, unrelated region hatched, radius callout to neighboring equal-ish arc, thickness dimension on oblique projected gap, swapped 12/20 width targets, misused Ø instead of R, closed chain, incorrect title/scale.
- Unsupported fake flat pattern/K-factor/blank, guessed Ra/material/fit or production label, missing or hidden contour/glyph, altered source requirement hash. Require independent actual model/PDF checks and exact replay before count.

Analytical proof and future CAD/renderer implementation separate. No certification, airflow/safety/load claim, aircraft structure or vehicle compliance.
