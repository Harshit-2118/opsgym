# opsgym stream baselines v0 (generated)

- stream seeds: 0..29
- evaluation set: 30 sealed test-split tasks per component per phase (returning phases share theirs)
- training: 150 steps per phase; pool of 32 training seeds per (phase, component) per stream seed
- bandit: epsilon 0.2, alpha 0.1 (unbiased constant step size), keyed by family, arms random, greedy, sample32
- opsgym: 0.1.0 (commit 8304306)
- python: 3.12.14
- ortools: 9.15.6755
- wall time: 633 s (10 s evaluation tables) with 8 processes

Mean ± 95% CI (Student t) over stream seeds. Scores are mean linear verifier rewards on each phase's sealed evaluation set. TTD is censored at T - j for phases that never decay (a lower bound); `decayed` is the mean number of phases (of T - 1) that decayed. Fixed policies have identical rows, so their BWT, FWT and forgetting are exactly 0, and greedy and oracle are deterministic (CI 0).

## FamilyShift

A new task family arrives in every phase; earlier families do not recur.

Phases: `knapsack` → `jobshop` → `cvrp` → `rostering`

| method | ACC | BWT | FWT | forgetting | AURC | TTD (δ=0.05) | decayed |
|---|---|---|---|---|---|---|---|
| random | 0.591 ± 0.005 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.591 ± 0.005 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| greedy | 0.780 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.780 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| oracle | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-sequential | 0.836 ± 0.010 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.836 ± 0.010 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-uniform | 0.836 ± 0.010 | 0.001 ± 0.002 | 0.000 ± 0.000 | -0.000 ± 0.002 | 0.836 ± 0.010 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-curriculum | 0.834 ± 0.010 | 0.000 ± 0.002 | 0.000 ± 0.000 | -0.000 ± 0.002 | 0.834 ± 0.010 | 2.989 ± 0.023 | 0.033 ± 0.068 |

Mean R (rows: after training through phase i; columns: phase j) for the bandit:

`bandit-sequential`

| | knapsack | jobshop | cvrp | rostering |
|---|---|---|---|---|
| b (untrained) | 0.848 | 0.468 | 0.549 | 0.437 |
| after knapsack | 0.978 | 0.468 | 0.549 | 0.437 |
| after jobshop | 0.978 | 0.885 | 0.549 | 0.437 |
| after cvrp | 0.978 | 0.885 | 0.836 | 0.437 |
| after rostering | 0.978 | 0.885 | 0.836 | 0.644 |

`bandit-uniform`

| | knapsack | jobshop | cvrp | rostering |
|---|---|---|---|---|
| b (untrained) | 0.848 | 0.468 | 0.549 | 0.437 |
| after knapsack | 0.978 | 0.468 | 0.549 | 0.437 |
| after jobshop | 0.978 | 0.884 | 0.549 | 0.437 |
| after cvrp | 0.978 | 0.885 | 0.838 | 0.437 |
| after rostering | 0.978 | 0.885 | 0.840 | 0.643 |

`bandit-curriculum`

| | knapsack | jobshop | cvrp | rostering |
|---|---|---|---|---|
| b (untrained) | 0.848 | 0.468 | 0.549 | 0.437 |
| after knapsack | 0.978 | 0.468 | 0.549 | 0.437 |
| after jobshop | 0.978 | 0.886 | 0.549 | 0.437 |
| after cvrp | 0.978 | 0.886 | 0.834 | 0.437 |
| after rostering | 0.978 | 0.885 | 0.836 | 0.637 |

Paired difference, curriculum − uniform replay (same stream seeds):

| metric | curriculum − uniform |
|---|---|
| ACC | -0.003 ± 0.012 |
| BWT | -0.001 ± 0.003 |
| forgetting | 0.000 ± 0.002 |
| AURC | -0.002 ± 0.012 |

## ScaleDrift

The same three families (jobshop, cvrp, rostering) grow from easy to medium to hard to hard+ sizes.

Phases: `easy` → `medium` → `hard` → `hard+`

| method | ACC | BWT | FWT | forgetting | AURC | TTD (δ=0.05) | decayed |
|---|---|---|---|---|---|---|---|
| random | 0.464 ± 0.003 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.464 ± 0.003 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| greedy | 0.792 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.792 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| oracle | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-sequential | 0.787 ± 0.006 | -0.027 ± 0.010 | 0.348 ± 0.009 | 0.030 ± 0.009 | 0.798 ± 0.004 | 2.556 ± 0.161 | 0.800 ± 0.301 |
| bandit-uniform | 0.789 ± 0.006 | -0.007 ± 0.009 | 0.330 ± 0.007 | 0.010 ± 0.007 | 0.792 ± 0.004 | 2.678 ± 0.171 | 0.567 ± 0.305 |
| bandit-curriculum | 0.791 ± 0.003 | -0.010 ± 0.006 | 0.340 ± 0.006 | 0.012 ± 0.006 | 0.794 ± 0.004 | 2.567 ± 0.167 | 0.767 ± 0.272 |

Mean R (rows: after training through phase i; columns: phase j) for the bandit:

`bandit-sequential`

| | easy | medium | hard | hard+ |
|---|---|---|---|---|
| b (untrained) | 0.653 | 0.487 | 0.346 | 0.329 |
| after easy | 0.957 | 0.801 | 0.634 | 0.577 |
| after medium | 0.949 | 0.805 | 0.688 | 0.654 |
| after hard | 0.918 | 0.796 | 0.733 | 0.717 |
| after hard+ | 0.898 | 0.783 | 0.734 | 0.733 |

`bandit-uniform`

| | easy | medium | hard | hard+ |
|---|---|---|---|---|
| b (untrained) | 0.653 | 0.487 | 0.346 | 0.329 |
| after easy | 0.965 | 0.805 | 0.633 | 0.575 |
| after medium | 0.950 | 0.801 | 0.662 | 0.616 |
| after hard | 0.952 | 0.809 | 0.708 | 0.685 |
| after hard+ | 0.936 | 0.801 | 0.717 | 0.701 |

`bandit-curriculum`

| | easy | medium | hard | hard+ |
|---|---|---|---|---|
| b (untrained) | 0.653 | 0.487 | 0.346 | 0.329 |
| after easy | 0.967 | 0.806 | 0.636 | 0.581 |
| after medium | 0.954 | 0.807 | 0.684 | 0.647 |
| after hard | 0.937 | 0.801 | 0.712 | 0.693 |
| after hard+ | 0.928 | 0.800 | 0.727 | 0.709 |

Paired difference, curriculum − uniform replay (same stream seeds):

| metric | curriculum − uniform |
|---|---|
| ACC | 0.002 ± 0.007 |
| BWT | -0.003 ± 0.011 |
| forgetting | 0.001 ± 0.010 |
| AURC | 0.002 ± 0.006 |

## ConstraintDrift

Knapsack, rostering and job-shop tasks gain constraint types phase by phase: shift-sequence rules, a second capacity dimension, then a consecutive-day limit, day-off requests and machine maintenance windows.

Phases: `base` → `+sequence-rules` → `+second-capacity` → `+rest-limits-and-maintenance`

| method | ACC | BWT | FWT | forgetting | AURC | TTD (δ=0.05) | decayed |
|---|---|---|---|---|---|---|---|
| random | 0.537 ± 0.003 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.537 ± 0.003 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| greedy | 0.853 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.853 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| oracle | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-sequential | 0.859 ± 0.002 | -0.002 ± 0.003 | 0.278 ± 0.002 | 0.005 ± 0.002 | 0.859 ± 0.002 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-uniform | 0.854 ± 0.005 | -0.002 ± 0.003 | 0.275 ± 0.003 | 0.005 ± 0.002 | 0.854 ± 0.005 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-curriculum | 0.860 ± 0.001 | -0.006 ± 0.003 | 0.278 ± 0.002 | 0.007 ± 0.002 | 0.861 ± 0.001 | 3.000 ± 0.000 | 0.000 ± 0.000 |

Mean R (rows: after training through phase i; columns: phase j) for the bandit:

`bandit-sequential`

| | base | +sequence-rules | +second-capacity | +rest-limits-and-maintenance |
|---|---|---|---|---|
| b (untrained) | 0.557 | 0.581 | 0.527 | 0.519 |
| after base | 0.849 | 0.883 | 0.868 | 0.688 |
| after +sequence-rules | 0.841 | 0.882 | 0.881 | 0.698 |
| after +second-capacity | 0.842 | 0.883 | 0.880 | 0.697 |
| after +rest-limits-and-maintenance | 0.847 | 0.885 | 0.874 | 0.830 |

`bandit-uniform`

| | base | +sequence-rules | +second-capacity | +rest-limits-and-maintenance |
|---|---|---|---|---|
| b (untrained) | 0.557 | 0.581 | 0.527 | 0.519 |
| after base | 0.853 | 0.881 | 0.863 | 0.686 |
| after +sequence-rules | 0.844 | 0.882 | 0.877 | 0.695 |
| after +second-capacity | 0.844 | 0.884 | 0.878 | 0.695 |
| after +rest-limits-and-maintenance | 0.845 | 0.885 | 0.877 | 0.809 |

`bandit-curriculum`

| | base | +sequence-rules | +second-capacity | +rest-limits-and-maintenance |
|---|---|---|---|---|
| b (untrained) | 0.557 | 0.581 | 0.527 | 0.519 |
| after base | 0.857 | 0.884 | 0.859 | 0.682 |
| after +sequence-rules | 0.842 | 0.879 | 0.877 | 0.696 |
| after +second-capacity | 0.838 | 0.881 | 0.885 | 0.701 |
| after +rest-limits-and-maintenance | 0.841 | 0.882 | 0.881 | 0.834 |

Paired difference, curriculum − uniform replay (same stream seeds):

| metric | curriculum − uniform |
|---|---|
| ACC | 0.006 ± 0.005 |
| BWT | -0.004 ± 0.004 |
| forgetting | 0.002 ± 0.003 |
| AURC | 0.006 ± 0.005 |

## Recurring

Two distributions alternate, A B A B (easy, then hard, jobshop and rostering), to test retention and relearning.

Phases: `A1` → `B1` → `A2` → `B2`

| method | ACC | BWT | FWT | forgetting | AURC | TTD (δ=0.05) | decayed |
|---|---|---|---|---|---|---|---|
| random | 0.488 ± 0.005 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.488 ± 0.005 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| greedy | 0.792 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.792 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| oracle | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 1.000 ± 0.000 | 3.000 ± 0.000 | 0.000 ± 0.000 |
| bandit-sequential | 0.805 ± 0.004 | -0.018 ± 0.011 | 0.314 ± 0.009 | 0.019 ± 0.010 | 0.808 ± 0.003 | 2.156 ± 0.263 | 1.333 ± 0.384 |
| bandit-uniform | 0.809 ± 0.003 | -0.000 ± 0.010 | 0.326 ± 0.005 | 0.007 ± 0.007 | 0.808 ± 0.003 | 2.633 ± 0.202 | 0.600 ± 0.319 |
| bandit-curriculum | 0.807 ± 0.003 | -0.008 ± 0.011 | 0.317 ± 0.006 | 0.013 ± 0.009 | 0.807 ± 0.003 | 2.178 ± 0.253 | 1.267 ± 0.366 |

Mean R (rows: after training through phase i; columns: phase j) for the bandit:

`bandit-sequential`

| | A1 | B1 | A2 | B2 |
|---|---|---|---|---|
| b (untrained) | 0.667 | 0.273 | 0.667 | 0.273 |
| after A1 | 0.956 | 0.569 | 0.956 | 0.569 |
| after B1 | 0.903 | 0.703 | 0.903 | 0.703 |
| after A2 | 0.921 | 0.683 | 0.921 | 0.683 |
| after B2 | 0.915 | 0.695 | 0.915 | 0.695 |

`bandit-uniform`

| | A1 | B1 | A2 | B2 |
|---|---|---|---|---|
| b (untrained) | 0.667 | 0.273 | 0.667 | 0.273 |
| after A1 | 0.955 | 0.568 | 0.955 | 0.568 |
| after B1 | 0.936 | 0.678 | 0.936 | 0.678 |
| after A2 | 0.921 | 0.687 | 0.921 | 0.687 |
| after B2 | 0.934 | 0.685 | 0.934 | 0.685 |

`bandit-curriculum`

| | A1 | B1 | A2 | B2 |
|---|---|---|---|---|
| b (untrained) | 0.667 | 0.273 | 0.667 | 0.273 |
| after A1 | 0.961 | 0.565 | 0.961 | 0.565 |
| after B1 | 0.907 | 0.689 | 0.907 | 0.689 |
| after A2 | 0.915 | 0.690 | 0.915 | 0.690 |
| after B2 | 0.925 | 0.690 | 0.925 | 0.690 |

Paired difference, curriculum − uniform replay (same stream seeds):

| metric | curriculum − uniform |
|---|---|
| ACC | -0.002 ± 0.004 |
| BWT | -0.008 ± 0.017 |
| forgetting | 0.006 ± 0.012 |
| AURC | -0.001 ± 0.004 |

