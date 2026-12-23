# Contributing

Start with an issue that includes a minimal Markdown example, expected output and the observed result. Replace private repository names and sensitive values before posting.

## Local checks

Use Python 3.10+ and Git. From the repository root in a virtual environment, run

```sh
python -m pip install -e .
python -m unittest -v
readme-preflight --repo YeshwanthRajSelvaraj/readme-preflight
```

The CLI reads HEAD. Use unit tests while editing uncommitted rules. Add a failing example and a clean counterpart for each new rule. Keep checks offline and avoid executing commands from Markdown.

For new clone flags, test both a correct repository and a mismatch. Unknown options are skipped to avoid mistaking option values for URLs.
