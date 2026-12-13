# Saved experiment runs

Each case has a folder at `runs/<case-id>/`:

- `maps/tree.txt`: the dependency map given to the model.
- `maps/timing.json`: how long it took to build the map.
- `diagnoses/<condition>/run-N.json`: the run log and diagnosis. We also keep unfinished attempts.

`<condition>` is `baseline` or `with-tree`, and `N` is 1, 2 or 3.

Map timings include source parsing, import resolution, and tree rendering.
Snapshot preparation, module imports, file saving, and map comparison are excluded
from `map_build_seconds`.
The timing command measures one build from an existing local snapshot, with no
warm-up runs. It checks that the rebuilt map exactly matches the saved `tree.txt`.
Each map is built once and reused for all three diagnosis runs.
