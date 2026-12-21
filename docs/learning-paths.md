# Choose a learning path

The [tutorial map](tutorials/00-roadmap.md) contains **15 tutorials in three levels**:
Introduction (Beginner), Explore (Intermediate), and Build (Expert).
The IDs T1-T15 are the same in page titles, navigation and these paths.

For a short practical introduction, follow **first execution → T4 → T5 → T10**
in the [recommended starting path](tutorials/00-roadmap.md). You do not need
Pygame, Manim or all 15 lessons to use the library.

## 1. I want to understand PN and RAPN

**T1 → T2 → T3**

Start with [Petri nets and resources](tutorials/from-petri-nets-to-rapn.md), follow the
[rover mission](tutorials/09-interactive-mission.md), then try the
[architecture lab](tutorials/10-interactive-architectures.md).
You can understand the examples in the browser without installing Core.

---

## 2. I want to study how RAPN works

**T1 → T2 → T4 → T5 → T7 → T8 → T9 → T10 → T11**

After [installation](installation.md) and [first execution](getting-started.md),
write a model, inspect its states, explore battery behavior and resource admission,
and compare repeated executions. Add **T6** for interactive scenes and **T12**
for modular models. Use the [tutorial map](tutorials/00-roadmap.md) for links and prerequisites.
This path suits students and researchers learning the mechanisms and their limits.

---

## 3. I want to build and evaluate my own model

**T4 → T5 → T6 → T7 → T8 → T10 → T11 → T12 → T13 → T14**

Use [T13](tutorials/11-shared-model.md) to connect one graph to headless execution,
Pygame and Monte Carlo campaigns. Then [T14](tutorials/08-external-projects.md)
creates an independent project with your own inputs. Add
[T15](tutorials/06-trace-animation.md) to replay a saved execution as a movie.
This path suits researchers and industry practitioners preparing a reusable study.
New users can first skim T1-T2.

---

For repository validation rather than learning the model, use
[developer checks](developer-testing.md) and the [release checklist](release-checklist.md).
