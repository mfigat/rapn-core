# Learning paths by goal

This page is for readers who want to be guided through the repository depending
on what they are trying to achieve.

## Path A - understand the RAPN idea

Read in this order:

1. [RAPN concepts](concepts.md)
2. [RAPN research article](research.md)
3. [Article case study](article-case-study.md)
4. [Examples overview](examples.md)

Use this path if your main goal is to understand the formalism and the
motivation for using executable models for architecture evaluation.

## Path B - run a simple RAPN model headless

1. [Installation](installation.md)
2. [Local setup and validation](local-testing.md)
3. [Repository tour and quick start](getting-started.md)
4. [Tutorial roadmap](tutorials/00-roadmap.md)
5. [Tutorial 1 - define a model](tutorials/01-model-definition.md)
6. [Tutorial 2 - configure a headless run](tutorials/02-headless-config.md)
7. [Generated reports and outputs](reports.md)

Use this path if you want to create or run a model and inspect `timeline.html`,
`marking.html`, or `combined.html`.

## Path C - define a Pygame scene

1. [Installation](installation.md) - include the `pygame` extra
2. [Interactive Pygame](pygame.md)
3. [Tutorial 3 - Pygame scene configuration](tutorials/03-pygame-scene.md)
4. [Graphviz visualization](visualization.md)

Recommended tutorial example: **mass–spring–damper**. It is simple enough to
understand and stable enough to use as a tutorial example.

## Path D - run Monte Carlo analysis

1. [Tutorial 1 - define a model](tutorials/01-model-definition.md)
2. [Tutorial 4 - Monte Carlo configuration](tutorials/04-monte-carlo.md)
3. [Monte Carlo analysis](monte-carlo.md)
4. [Generated reports and outputs](reports.md)

Use this path if you want to understand how parameters, success/failure
criteria, repetitions, and output plots are defined.

## Path E - compare multiple scenarios or architectures

1. [Tutorial 4 - Monte Carlo configuration](tutorials/04-monte-carlo.md)
2. [Tutorial 5 - campaigns](tutorials/05-campaigns.md)
3. [Experiment campaigns](campaigns.md)
4. [Companion experiments](reproducibility.md)

Use this path if you want to define a full experimental study in which multiple
scenarios share a common evaluation protocol.

## Path F - check whether your checkout still works

1. [Local setup and validation](local-testing.md)
2. `./scripts/validation/smoke.sh`
3. `./scripts/validation/check_trace_size.sh`
4. `./scripts/validation/check_release.sh`

This is the recommended path if you have not touched the repository for a long
time and want to confirm that the environment, examples, and documentation are
still in a consistent state.
