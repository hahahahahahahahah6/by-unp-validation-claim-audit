# Belarus payer account number claim audit

This tool compares selected documentation statements about the Belarus payer account number with static Python call evidence. It does not execute the inspected project or establish ownership of an identifier. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m by_unp_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.by.unp` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate unp number
no unp validation
documented-by-unp-validation-claim-false
documented-no-by-unp-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, the identifier has nine characters, numeric for organisations and alphanumeric for individuals. It contains a region identifier, serial and final check digit. The module checks length, format, region component and checksum in that order. The checksum weights the first eight characters by 29, 23, 19, 17, 13, 7, 5 and 3 and compares the sum modulo 11 to the last digit; a result of 10 raises an error. Compaction removes spaces, uppercases, strips a leading Latin or Cyrillic prefix and maps Cyrillic lookalikes to Latin; hyphens remain. The module exposes `validate`, `is_valid`, `compact`, `clean` and `calc_check_digit`, but no `format` or public `checksum`. Its network-based `check_nalog` is not evidence for this scanner. The scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
