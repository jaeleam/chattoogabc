# Review: map data's v3 test patch v0 (map-data 4e046fa) against creatures/v3

Creature design, Dec 1. Measured from the patch's JSON (v3 frame). DO NOT PULL applies to both.

## Holds
- **Guaranteed gopher tortoises:** the 6 chapter 4 burrows are 52–108 m from the chapter 4 centre (spec: 40–120 m). 62 burrows in all, the nearest 303 m from the waking spring and 276 m from the boardwalk pool. Good.
- **Waking spring:** no gator water within 400 m (the nearest is the boardwalk pool at 1,090 m; the other candidates are 2.5 km+). Good.
- **The ford:** no gator water near it (the nearest candidate's edge is ~360 m away). Good.
- **Gator water #1 (the boardwalk pool):** seen from the trade camp before the player wades: right for the first readable danger. Its depth (2.1 m) is in the swim class.
- **Candidates' depth:** all are in the swim class (1.6–3.25 m), so "deep water only" holds.
- **The carapace shelter:** 155 m from the chapter 4 centre. Fine as a shelter and landmark.

## Needs a change
1. **Causeway 1 ends in gator water #1.** Its south end (3909.6, 7528.7) is ~11 m from the boardwalk pool's centre, and the pool's radius is 17 m, so the causeway runs into the pool. Causeways are the safe lanes. Ask: route the causeway's end around the pool with at least 4 m of dry ground between the path and the water, and put the gator's basking bank on the far side, at least 20 m from the causeway and the boardwalk.
2. **Candidate 5 (3837, 5675) sits beside causeway 1** (its edge is ~23 m from the path's centre line). Keep it, but mark its causeway-facing shore "no basking bank", so the gator is seen across the water, never beside the path. Same rule for any gator water within 30 m of a causeway.
3. **The glyptodont grazing ground is too far to read.** Its centre is 366 m from the chapter 4 centre and 506 m from the carapace ("in sight of the live herd"). A 1.5 m glyptodont is readable (16 px at 1080p) to about 80 m and is 4–5 px at 400–500 m. Ask: move the grazing ground's centre to about 120–150 m from the chapter 4 centre and 100 m from the carapace, or add a watch spot (a rise) within 60–90 m of the ground's edge. The spec stages the herd 80–150 m from the chapter goal.

## Notes for the build (no map change needed)
- **Big candidates:** the gator-water candidates are large (up to ~17 ha). One gator per ~2 ha of marked water, at most 4 per pool, each 40 m+ apart.
- **Marking:** the marking is the visible tell (dark, still, sedge-fringed, slide marks); clear, shallow or moving water stays gator-free even inside a candidate's outline.
