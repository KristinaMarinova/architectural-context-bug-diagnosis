# Saved experiment runs

Each case has a folder at `runs/<case-id>/`:

- `maps/tree.txt`: the dependency map given to the model.
- `maps/timing.json`: how long it took to build the map.
- `diagnoses/<condition>/run-N.json`: the run log and diagnosis. We also keep unfinished attempts.

`<condition>` is `baseline` or `with-tree`, and `N` is 1, 2 or 3.
