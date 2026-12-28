# СПУРВ.0357 — декоративная оболочка интерьерного учебного стенда, source-only

Оригинальный наземный гражданский лабораторный/выставочный демонстратор. Не модель реальной авиационной детали, не полетное оборудование, не копирование каталога. [Airbus public passenger cabin overview](https://www.airbus.com/en/products-services/commercial-aircraft/passenger-aircraft) даёт только концептуальную отраслевую тему декоративного интерьера. Изображения, размеры, конструкция и требования Airbus не использованы; никакая реальная авиационная функция, пожаростойкость, сертификация, безопасность, крепление или нагрузка не заявляются.

## Distinctness

- 0297: плоская центральная панель с двумя возвратными кромками, одна прервана. Здесь **центральная оболочка сама имеет две разные истинные касательные кривизны**, непрерывные разные окончания (одна закругленная открытая вертикальная кромка, другая J-образная с дополнительным изгибом), отдельный демонстрационный контактный элемент.
- 0298: три неполных стенки, раздельные углы, центральная плоская область. Здесь не короб и нет трех стенок.
- 0307: статический замкнутый прямоугольный воздуховод с истинными переходными сечениями. Здесь открытая оболочка без канала, не аэродинамика/поток.
- 0347: плоская крышка с двумя открытыми отбортовками и цельным конечным продольным ребром. Здесь непрерывно криволинейная оболочка без ребра, разный тип возвратов, вторая отдельная деталь с номинальным контактом.
- 0355: полимерная деталь, другой source family; здесь не утвержден материал/литьё/полимер, отличия по двум цилиндрическим кривизнам, возвратам и сборочной идентичности.

## Analytic nominal model, independent later witness

YZ midsurface cross section; X extrusion 150. Main shell S1 R50 turning 25°, S2 R80 turning 20°; start tangent +20°, shared tangent −5°, final −25°. Distinct arc centers are calculated independently from source start points, tangent angles and signed radius: N(t)=(-sin t,cos t), C=P+sRN(t0), Q=C−sRN(t1). Line/arc continuity must be verified before and after import, not inferred from exported face names.

Left outward return begins at main left edge and traverses backwards: arc R5 70° to vertical, line 8. Right begins at main right edge: R6 arc65° to vertical, line12, R3 arc90° turning toward inside, line6. Different topology (one vs two bend arcs) and open free edges. Use exact planar parallel offsets ±1 and normal closures before extrude. 2mm true normal thickness; radii pairs 49/51,79/81,4/6,5/7,2/4. No tessellated substitute or faceted approximation accepted. Check actual two longitudinal edge closures, end curves, tangent continuity and absence of self-intersections.

Midsurface cross-section length:
L = π/180·(50·25+80·20+5·70+6·65+3·90)+8+12+6 = 93.3697091mm.
Ideal symmetric offsets of unobstructed smooth curve give cross-section area 2L, extruded volume 2L·150 = 28010.9127381mm³. Numerical source constants are independent analytic expectations, not measured CAD. Geometry acceptance must use actual imported solid face pairs and normal rays across main curves, return bends and free edges at multiple non-end x sections. Compare smooth intervals/tangent station coincidence and local normals, exact center/radius, actual open curvature (not flat centre or single-radius compromise). Volume alone not proof.

Rail O2_RAIL is a separate annular sector, x20..130, relative to center of S2, radius75..79, polar angles71..78°; nominal outer cylinder R79 contacts shell inner S2 over exact interval, area79·7π/180·110 =1061.68378399 mm². Volume 0.5(79²−75²)·7π/180·110 =4139.22285403mm³. Rail is strictly decorative demonstrator with **undefined attachment**, not a structural support, no fasteners in source. Both parts in common local system, actual XCAF proper identity transforms, two unique definitions/two occurrences, exactly 1 each. Verify no positive volume intersection, exact overlap on intended curved face only, no fake contact to wrong main radius or hook; ensure actual rail ends x20/130, shell ends x0/150. In x10/x140 cuts rail absent from material section (full cuts can still show geometry behind); x75 through both. Assembly total V32150.1355921mm³ candidate.

## ESKD sources, sheet plan, requirements gaps

- [ГОСТ Р 2.109-2023 official](https://protect.gost.ru/gost/details/b88d9f1e-79f8-43ec-ba93-23fb5696d1bb) §§4/7 requirements for drawing/assembly; without joining, working materials, tolerance/control, loads and documentation not a production assembly sheet.
- [ГОСТ Р 2.106-2019 official](https://protect.gost.ru/gost/details/a65c2b20-2cfb-4326-abd5-3aad62db747c), [Изм.1](https://protect.gost.ru/gost/changesdetails/bd5a6af7-d1c4-4fd6-98fc-4d6bf90a3103) separate spec form2. Two real positions counts1+1, document СБ separately. No fake fastening or parts; no fabricated detail drawings in spec.
- [ГОСТ 2.305-2008](https://protect.gost.ru/gost/details/cbeccb9a-67df-45fa-9c67-c391a43bbbc9) separate view/full cut/removed section, and [ГОСТ 2.307-2011](https://protect.gost.ru/gost/details/62de9da6-e1a7-4023-955e-7dd9777eaab6) dimension role and true physical radius. Current snapshot legacy editions; transitions 01.10.2027, no mixed future rules. Mid-surface is reference geometry absent physical edge; dimension actual surfaces/angles, thickness normal, free-edge lengths, positions, true apposition radius; independently check no overdimensioned chains.
- ГОСТ 2.303-68, 2.304-81, 2.306-68, Р2.104-2023, Р2.316-2023 for line/section/form1/TТ. No hidden or false outlines. Graph26 complete СБ, Form2 no graph26.
- [ASCON v25 neutral layer formula](https://help.ascon.ru/KOMPAS/25/ru-RU/779_92_4_1_opredelenie_dliny_ra.html) geometry midsurface is not confirmed technological neutral layer. No K-factor, blank, flattening or process; no actual manufacturing instruction.

Candidate A2/A1 assembly drawing: principal end or side view to express actual curved shell, longitudinal view with finite rail position, transverse x75 full cut through contact/rail (distinct hatching), x10 section/cut to see shell without rail, optional x140 if truly needed for rail ends. Use removed section only when intended, otherwise actual rear geometry per 2.305 rather than outline-only. Two position leaders on actual parts; nominal overall dimensions reference, actual assembly placement dimensions based on source, no assumed fits. If separate detailing issued later, define only source-authorized geometry, document missing requirements; don't identify a production-ready standalone shell or rail.

## Targeted negative hypotheses (not yet run)

- Replace two different main radii by one circle with similar total length/gabarit, swap R50/R80 while volume preserved by changing arc sweep/straight length, kink at shared tangent with same volume, wrong curvature sign, faceted instead of analytic.
- Swap dissimilar return ends, remove right hook and compensate length on other edge, close opening, change one end's radius pair and compensate area, wrong normal thickness only at curved portions while vertical/plan measurement unchanged.
- Wrong rail center with same volume or shifted x20..130, move rail to wrong main curvature (e.g. R50 region), wrong arc interval, nominal area but wrong addresses, duplicate occurrence, fuse shell/rail, tiny positive penetration with unchanged part volumes, gap while preserving same part volume; require contact on S2 R79 only.
- False extra fastener, changed position ID/BOM quantity, invented joining method or support function/load, counterfeit aircraft certification or material/fire/strain properties, guessed flat pattern. Must block all unprovided requirements.
- Wrong cut loci/arrow, hatch rail in x10 shell-only section as actual cut material, omit visible rear contour in full cut, mislabel actual radii/position, thin projection thickness instead of normal, shifted callout to neighboring radius, wrong lineweight/font/scale, missing field26, wrong specification numbering; independent physical check and exact replay before count.

No actual STEP/PDF/acceptance yet; no manufacturing or certification claim.
