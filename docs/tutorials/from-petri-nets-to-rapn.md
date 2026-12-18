# From Petri nets to RAPN

Use the executable models in `examples/teaching` to explore timed actions,
stochastic durations, real markings, resource use and charging. These are small,
self-contained exercises. The library provides a general trace renderer;
authored lecture-film production is separate from the public package.

1. Run `rapn examples/teaching/04_timed.yaml --steps 60 --trace-detail full
   --step-log-interval 1 --save-trace-json --no-save-html-analysis
   --output-dir generated/timed` (join these lines into one shell command).
2. Follow [Replay a recorded execution](06-trace-animation.md) to render that
   exact JSON using `rapn-animate`.
3. Change one duration or resource rate, record a **new** trace and compare it
   with the original. Do not mix the changed YAML with the old trace.

For a fully worked first example, start with the mission in the replay tutorial.
Continue with [one graph across workflows](11-shared-model.md),
[charging limits](07-battery-resource-limits.md) and [campaign reports](05-campaigns.md).
