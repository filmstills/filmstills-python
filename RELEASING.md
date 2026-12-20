# Releasing

A release is needed when the API changes (`openapi.json`) or the client itself does, not with every release of the site.

1. `python scripts/generate.py --fetch` takes the live API description and rewrites the generated files. Tests fail until new methods and parameters are added to `src/filmstills/_sync.py`.
2. Raise the version in `src/filmstills/_version.py` and describe the change in `CHANGELOG.md`.
3. Merge to `main`, then push the tag: `git tag v0.1.0 && git push origin v0.1.0`.

GitHub Actions runs the tests and publishes to PyPI. There is no token: PyPI trusts the workflow `publish.yml` with the environment `pypi` ([trusted publishing](https://docs.pypi.org/trusted-publishers/)).
