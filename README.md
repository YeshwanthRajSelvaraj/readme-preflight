# README Preflight

Check whether a new contributor can follow your README from a clean clone.

A project I reviewed had a working build and a clone command pointing to a deleted repository. Another linked to a different project. README Preflight checks the instructions against the files and repository name that contributors actually receive.

[Broken example](examples/broken.md) · [Corrected example](examples/fixed.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

## Try it

Requires Git and Python 3.10 or newer. In a virtual environment, install from source and run the checker from any Git repository.

```sh
python -m pip install "git+https://github.com/YeshwanthRajSelvaraj/readme-preflight.git@v0.2.0"
readme-preflight
```

**The checker reads the last commit (HEAD).** Staged changes, uncommitted edits and untracked files are invisible. Commit your fixes before rerunning. No GitHub token or network access is needed during a check.

### Reproduce three findings

```sh
git clone https://github.com/YeshwanthRajSelvaraj/readme-preflight.git
cd readme-preflight
readme-preflight --repo alice/demo --readme examples/broken.md
```

```text
examples/broken.md:3 [case] Use 'examples/fixed.md' instead of 'examples/Fixed.md'.
examples/broken.md:3 [missing] No committed path 'examples/gone.md'.
examples/broken.md:6 [clone] Clones alice/old, expected alice/demo.
3 finding(s) in examples/broken.md at HEAD
```

Run the same command with `examples/fixed.md` for a clean result.

## Use it in a project

| Command | Purpose |
| --- | --- |
| `readme-preflight ../project` | Check another checkout |
| `readme-preflight --repo owner/project` | Override the expected GitHub name, useful in forks |
| `readme-preflight --readme docs/start.md` | Check a different file relative to the repository root |
| `readme-preflight --json` | Get structured findings for a script |

Exit codes are **0** for a clean check, **1** for findings and **2** for a usage or repository error.

### GitHub Actions

Add this workflow to your project in `.github/workflows/readme.yml`.

```yaml
name: README
on: [push, pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install "git+https://github.com/YeshwanthRajSelvaraj/readme-preflight.git@v0.2.0"
      - run: readme-preflight
```

## How it works

```mermaid
flowchart LR
    H[Git HEAD] --> T[Tracked paths]
    H --> M[Markdown tokens]
    T --> L[Check local links and case]
    M --> L
    M --> C[Check clone commands]
    O[Origin or --repo] --> C
    L --> R[Text or JSON report]
    C --> R
```

The checker resolves relative Markdown links and images, including reference links, against the committed tree. It uses case-sensitive names even on Windows. Link line numbers identify the start of the containing Markdown block.

It checks single-line `git clone` commands in code blocks, including `--depth 1`, `--single-branch`, `--branch` and `--filter=blob:none`. Unknown flags are skipped conservatively. GitHub HTTPS and SSH origins are supported. With no recognized origin, provide `--repo` to enable repository comparisons. A deliberate clone of a dependency can trigger a finding.

External URLs, HTML attributes, heading anchors, absolute paths and complex shell commands are outside this version's scope. The checker never executes README commands.

---

If you find this project useful, please consider giving it a ⭐ star!
