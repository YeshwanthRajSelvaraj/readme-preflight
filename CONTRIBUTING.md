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

Good first contributions include tests for quoted paths and support for clone options such as `--depth 1`. Explain any changes to JSON output or exit codes in your pull request.
