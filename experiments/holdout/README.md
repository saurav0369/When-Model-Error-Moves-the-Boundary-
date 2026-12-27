# CleanCredit-v1-frozen

Prospectively frozen clean-room synthetic private-credit confirmation benchmark.

This package is independent of the missing historical `family2_covenants` executable source and must not be described as an exact reproduction of it.

The package was frozen and hashed before any `holdout_outputs/` directory existed.

## Run

```powershell
python .\holdout_runner.py
```

The runner deterministically generates the 20 accepted base-world holdout from the seed rule in `PREREGISTRATION.md`, evaluates the three matched regimes, performs the preregistered bootstrap analysis, and writes outputs to `holdout_outputs/`.

No external Python packages and no API calls are required.
