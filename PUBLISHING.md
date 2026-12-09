# Maintainer publishing checklist

1. Review all source and the MIT license. Set repository description: Find missing and inconsistent tests across CI matrix jobs. Suggested topics: junit, python, ci, testing, github-actions, developer-tools.
2. Enable Actions, check all CI jobs; enable private vulnerability reporting and configure Pages from main /docs.
3. Confirm the PyPI project name is available and that you control its registration. Configure PyPI Trusted Publishing for a reviewed release workflow with an environment approval. Never paste credentials into chat or source code. Test distributions before publishing.
4. Create a GitHub release for v0.1.0 only after review and successful CI. Attach verified build artifacts if desired. Do not publish a 1.0 release yet.
5. Track actual downstream usage via registry data and GitHub dependency graph. Do not count local tests, CI downloads, self-created dependent repositories or generated activity as community adoption. Ask real users for feedback without spam; respect upstream contribution policies.

## Local build

```sh
python -m pip install build twine
python -m build
python -m twine check dist/*
```

PyPI publication is not confirmed.
