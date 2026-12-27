<h1 align="center">When Model Error Moves the Boundary</h1>

<p align="center">
  <b>A planner can solve its model perfectly and still break the loan.</b><br>
  A small, fully checkable stress test for decision systems in private credit.
</p>

<p align="center">
  <a href="paper/when-model-error-moves-the-boundary.pdf">Paper</a> &nbsp;·&nbsp;
  <a href="#what-the-paper-shows">Result</a> &nbsp;·&nbsp;
  <a href="#why-it-happens">Why</a> &nbsp;·&nbsp;
  <a href="#follow-up">Follow-up</a> &nbsp;·&nbsp;
  <a href="#limits">Limits</a> &nbsp;·&nbsp;
  <a href="#reproduce">Reproduce</a> &nbsp;·&nbsp;
  <a href="#cite">Cite</a>
</p>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/slack-dark.svg">
  <img width="100%" alt="Sixty simulated borrowers placed by slack, the largest cash drain their plan can absorb. Every plan with slack below 15 fails under a 15-unit drain and every plan above it survives: 14 of 20 fail in the paper's holdout, 14 of 20 minimum-cash worlds and 17 of 20 leverage-style worlds fail in the follow-up." src="assets/slack-light.svg">
</picture>

Accepted at *Structuring the Unstructured: AI in Private Markets*, a non-archival workshop at ICAIF '26. Not presented.

## What the paper shows

A borrower plans its investments over eight periods. It has debt to service, a credit line, a limit it must not
cross, and a known chance of recession. The planner checks every possible plan, so it never makes an optimization
mistake. Then the recession brings something its model left out.

| What the model left out | Plans that fail in recession | Value kept |
|---|---:|---:|
| Nothing | 0 of 20 | 100% |
| The credit line is cut, but the plan never used it | 0 of 20 | 100% |
| **15 units of cash drain away** | **14 of 20** | **51.3%** |
| The same drain, with a plan that knew about it | 0 of 20 | 100% |

The last row is the point. A safe plan existed every time. The planner missed it because of what its model left out,
not because it searched badly. Mean value lost is 13.80 units, 95% interval 10.22 to 17.35.

## Why it happens

*Added in December 2026, after the paper was accepted.*

The result comes down to one number per plan. Call it **slack**: the largest drain the plan can absorb, read off its
own recession path before any drain is applied.

| Limit | Slack |
|---|---|
| Minimum cash | lowest headroom + unused credit line |
| Leverage-style | lowest cash + the smaller of unused line and lowest headroom |

**A plan fails exactly when the drain is larger than its slack.** The rule matches the simulator in all 180
checks on the study's worlds and all 16,000 on 2,000 fresh ones. It also gives the failure rate at any drain size:

| Drain | 5 | 7.5 | 10 | 12.5 | 15 | 17.5 | 20 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Minimum cash | 0% | 3% | 20% | 53% | 81% | 98% | 100% |
| Leverage-style | 2% | 12% | 33% | 63% | 89% | 99% | 100% |

So the 70% in the paper depends on the setup: how much slack the selected borrowers had and how large the drain was. In these worlds the best nominal plan nearly always invests the maximum allowed, which leaves
the borrower's starting position to decide the slack.

The useful question for a real system is therefore not only how accurate its model is. It is how much slack the
chosen plan has left, and which omitted events are large enough to use it up.

## Follow-up

The paper's holdout has 19 minimum-cash worlds and only one leverage-style world. A second study, run the next day
with fresh seeds and its own written plan, used 20 of each and four drain sizes. It is not part of the paper.

| Drain | 5 | 10 | 15 | 20 |
|---|---:|---:|---:|---:|
| Minimum cash | 0/20 | 2/20 | 14/20 | 20/20 |
| Leverage-style | 0/20 | 8/20 | 17/20 | 20/20 |

The best plan that knew about the drain never failed.

Its protocol says the original frozen package was unavailable, so the simulator could not be compared and overlap
between the two sets of seeds could not be ruled out. The package has since been recovered. The simulator file is
identical and no seed is shared.

## Limits

- **Synthetic.** The borrowers, the 15-unit drain and the penalty for failure are benchmark choices. Nothing here
  estimates how often real loans fail.
- **Selected to be tight.** Worlds were admitted only if the nominal plan ran close to its limit and never used its
  credit line. The second condition is why cutting the line does nothing.
- **Decisions come before the shock.** The last investment is in period 5 and the recession starts in period 6, so
  the borrower cannot react. Waivers, amendments and sponsor support are left out.
- **No learned agent.** The planner is an exact optimizer. The paper does not test a language model, a learned policy
  or a robust-optimization method.
- **An internal freeze.** The code, seed rule and success criteria were packaged and hashed just before the holdout
  ran, in the same session, with no outside timestamp. The frozen file is called `PREREGISTRATION.md`, but the study
  was pre-specified, not publicly preregistered.

## Reproduce

```bash
pip install -r requirements.txt
python reproduce.py
```

This takes a few seconds. It checks the files against the hashes recorded in September 2026, re-runs the original
scripts on temporary copies, and compares the output with the saved results and with each number printed in the
paper. Only the follow-up summary needs SciPy; the simulator and the holdout use the standard library.

| Command | What it does |
|---|---|
| `python reproduce.py` | Checks every number in the paper and the follow-up |
| `python -m unittest discover tests` | Small cases you can verify by hand |
| `python analysis/failure_rule.py` | Re-derives the failure rule and drain table (about 15 seconds) |
| `python figures/make_figures.py` | Redraws the figure above (needs Matplotlib) |

The holdout's worlds were not picked by hand. The first seed comes from hashing a fixed phrase, and the first 20
worlds after it that pass the entry test are used. The rule is written in
[`experiments/holdout/PREREGISTRATION.md`](experiments/holdout/PREREGISTRATION.md).

## What is where

```
paper/                      PDF and LaTeX source
archives/                   the frozen package, exactly as hashed before the holdout
experiments/development/    40-world design stage, 29 September 2026
experiments/holdout/        the paper's 20 worlds, 29 September 2026
experiments/followup/       40-world follow-up, 30 September 2026
analysis/                   failure rule and drain sweep, December 2026
figures/, assets/           the figure on this page
tests/                      hand-checkable cases
reproduce.py                checks everything above
```

The files under `experiments/` are the originals and have not been edited. Some of them refer to an earlier
experiment whose code was lost. The paper mentions it as motivation and does not use its results.

## Cite

```bibtex
@misc{sharma2026boundary,
  title  = {When Model Error Moves the Boundary: A Prospective Stress Test for Private-Credit Decision Agents},
  author = {Sharma, Saurav},
  year   = {2026},
  note   = {Accepted at Structuring the Unstructured: AI in Private Markets, workshop at ICAIF '26 (not presented)},
  url    = {https://github.com/saurav0369/when-model-error-moves-the-boundary}
}
```

## License

MIT for the code (see [`LICENSE`](LICENSE)). `paper/acmart.cls` is the ACM template, under its own license.
