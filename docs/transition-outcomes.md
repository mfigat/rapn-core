# Unsuccessful transition execution: causes and outputs

A conceptual transition diagram may group unsuccessful attempts under one
`failed` label. That label does not specify the resulting marking. Distinguish
the cause, whether an active instance existed, and which outputs are produced.
For a compact diagram, use separate incoming edges labelled with both the
condition and its effect; a shared destination does not make the effects equal.

## Executable comparison

From a RAPN source checkout:

```bash
rapn src/rapn/templates/02_features/06_outcome_paths.yaml --steps 10 --no-save-trace
```

The model uses independent inputs and probabilities zero or one to expose
each branch deterministically. It is a semantic example, not a reliability
estimate. The step is 0.5 s.

| Path | Condition in this example | Observed effect |
|---|---|---|
| Unsuccessful activation | `StartFailure`, `fire_probability: 0` | `StartReady` remains 1; `StartRejected` becomes 1; `StartDone` remains 0. No active instance is created. |
| Unsuccessful completion | `CompletionFailure`, duration 2 s, `completion_probability: 0` | Input is consumed at activation; `CompletionRejected` becomes 1 at completion; `CompletionDone` remains 0. |
| Inhibition during execution | `InhibitedWork` starts with a 4 s duration; `RaiseStop` sets `StopSignal` after 1 s | The active instance is recorded as `inhibited` at 1 s. Both `AbortDone` and `AbortCompletionRejected` remain 0. The completion-outcome branch is not evaluated. |
| Successful completion | `SuccessfulWork`, duration 2 s, default success probabilities | `SuccessDone` becomes 1 at 2 s. |

The executor records activation failure as a failed-attempt event with
`event_type: firing_failed`, completion failure as `completion_failed` with
active-instance status `failed`, and inhibition with status `inhibited`.
Failed-attempt detail requires failed-transition logging; it is not an active
transition completion record. The marking differences above can be inspected
without relying on those optional logs.

Inhibition need not represent broken hardware: it may be a deliberate stop
after a task condition is achieved. By default, inhibition does not restore
normal input tokens. `rollback_on_inhibition: true` restores the input marking;
it does not roll back all action updates or resource changes already performed.

## Why the stop signal is an action update

The executor also checks future normal outputs of active transitions when
deciding whether another transition may start. A concurrent timer with an
ordinary output into `StopSignal` could therefore prevent the work from
starting at all. The example changes the signal during execution so that it
demonstrates interruption of an already active instance. The standalone
`02_features/02_action_inhibited` template uses the same distinction.

## Resource abort is a separate case

A resource-bound violation is different from both a failed activation attempt
and an unsuccessful completion. The executor contains a resource-interruption
path with status `interrupted` and the `_resource_error` marking. The example
above does not exercise or validate that path. Its results must not be cited
as a test of every abort mechanism or of transactional resource rollback.

The existing `01_basics/05_transition_failure` template illustrates completion
failure and recovery. It defines both failure-output fields, but its start
probability is one, so its default configuration cannot demonstrate activation
failure. Use `06_outcome_paths` for that distinction.

See [model fields](model-format.md), [execution concepts](concepts.md), and
[the template catalog](templates.md).
