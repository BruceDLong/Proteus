# Reference model snapshot

Archived November 29, 2026 from the published
[Infon Apps source](https://infomage.com/infonApps/assets/infonTester/).
These four files preserve the exact reference model used by the
[shared-addition investigation](../shared-addition-residual-bridge.md).
They are research evidence; they are not linked into the Proteus engine.

## Provenance

The files were copied without modification from the corresponding published URLs:

- [infon_model.py](https://infomage.com/infonApps/assets/infonTester/infon_model.py)
- [prefix_sections.py](https://infomage.com/infonApps/assets/infonTester/prefix_sections.py)
- [multiplicative_decompose.py](https://infomage.com/infonApps/assets/infonTester/multiplicative_decompose.py)
- [infon_ghosts.py](https://infomage.com/infonApps/assets/infonTester/infon_ghosts.py)

The [verification report](../shared-addition-residual-verification-results.json)
records every file's SHA256 hash and byte length. The report's execution timestamp
is UTC; the November 29 document date uses America/Denver.

## Reproduction

From this directory's parent, run:

```sh
python3 shared-addition-residual-verification.py \
  shared-addition-residual-source --max-size 64 \
  --output /tmp/shared-addition-residual-results.json
```

The script uses the Python standard library and these local files. It does not
download sources or modify the model. Its report distinguishes finite checks from
the general conditional proof in the note.

Keep this snapshot unchanged when comparing a later model. Pass that model's
separate directory to the verifier and retain its source hashes with its results.
