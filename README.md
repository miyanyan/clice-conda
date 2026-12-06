# clice-conda

Community-maintained Conda packages of stable [clice](https://github.com/clice-io/clice) releases for Linux, macOS and Windows on x64 and ARM64.

Install clice in the active Conda environment.

```sh
conda install -c https://prefix.dev/miyanyan/miyanyan clice
```

The workflow checks the latest stable release daily, verifies each official archive against its SHA-256, and installs and tests the resulting package on its target OS before publishing. A manual run can select a stable tag and build number. Leave **Publish** off for a test run.

The `PREFIX_CHANNEL` repository variable selects the prefix.dev channel. Its Repository Access settings grant read/write access to the GitHub workflow `miyanyan/clice-conda/.github/workflows/publish-conda.yml`. Rerunning a publication builds only platforms missing that version and build number.

The [recipe and packaging tests](packaging/conda) come from [clice-io/clice#1183](https://github.com/clice-io/clice/pull/1183).
