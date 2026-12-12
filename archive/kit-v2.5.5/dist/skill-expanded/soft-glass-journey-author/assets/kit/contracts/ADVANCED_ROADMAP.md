# Advanced Roadmap View — v1.9.4

## Contract

The Plan is a read-only projection of the committed reducer snapshot, sharing the same timeline, tickets and metrics as Kanban. The default view is Kanban; selecting Plano replaces it in the same panel. This feature does not connect to live Jira.

Hierarchy uses issue.parent, solution.initiative, defect.parent, and experiment.record.payload.solution. Solutions and epics are siblings below initiatives in the CPQD profile. Defects are children of stories. Other workflow profiles preserve their own relationships. Experiments currently have no separate issue entity: the row uses the event identifier and is labeled as a recorded experiment, not a Jira issue key. Status comes from the reducer; experiment records use Registrado. Existing scenario files without planSchedules remain valid.

Optional scenario property:

```json
{
  "planSchedules": {
    "ST-001": [
      { "atEvent": "EV-040", "start": 10, "end": 21 },
      { "atEvent": "EV-060", "start": 10, "end": 24 }
    ]
  }
}
```

Illustrative event IDs; the scenario author must use actual IDs from the scenario. Days are nonnegative simulated integer days (0–36500), inclusive bounds. Each atEvent must refer to a committed event at or after creation of the corresponding item, and each item may have only one plan revision per event. Latest visible revision wins in event order. Invalid references and inverted dates fail compilation. No schedule inferred from future events. Observed execution for board issues starts at commitment, ends at closure (or current simulated day); for solutions/defects it starts at proposal/finding and ends at decision/resolution; experiment records show the recording day. Unstarted or unscheduled items omit the corresponding bar. Plan changes are presentation metadata, not extra business events.

Progress for parent board issues is the percentage of direct child board issues closed successfully; defects, experiments and solutions do not inflate that denominator. Leaf issues show 0/100% by closure, not effort. Cancelled children remain in denominator and are not counted as successful. Solutions show 100% only when validated; otherwise unknown (no planned experiment count is currently modeled). Defects show 0/100% by resolution; experiment records show 100% for recorded evidence, not proof of a successful hypothesis.

## UX and motion

Hierarchy and temporal lanes use the same rows, expandable nodes, status, progress and available assignee avatars. Table width is adjustable, timeline can be hidden, horizontal scrolling is local, and the desktop table/header stay sticky. Details reuse existing dialogs. A newly created descendant temporarily opens its ancestor chain at the corresponding committed snapshot; manual collapse is respected until another child arrives. Row entry, displacement, progress fill, schedule/observed bars, day marker and highlight are driven by the virtual clock. Reduced motion uses settled values. No state mutation. No sound in this increment.

## Build and tests

```
python runtime/build.py --scenario scenarios/antifraude.roadmap.demo.json --out examples/advanced-roadmap.html
node --test tests/test_roadmap.cjs
python tests/test_roadmap.py
```

Existing HTML examples remain historical, not rebuilt. The current reference is advanced-roadmap.html. The demo dates are fictional, not CPQD commitments.
