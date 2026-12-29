# Release process (maintainers)

1. Update the current version in README, the application footer, the PDF `REPORT_VERSION` constant in `quality_pdf.py`, and the top CHANGELOG entry.
2. Run `python -m unittest -v`, the browser smoke tests and `python benchmark.py`; merge the reviewed changes into main.
3. In GitHub Actions, select **Publish release**, click **Run workflow**, choose main, and enter the documented version (e.g. v0.8.0).
4. The workflow validates the version, runs tests and a benchmark, and publishes a release with source archives from the exact verified commit.
5. Check Releases for the published tag and notes, and try the source ZIP.

To verify the release automation without changing any tags or releases, check **dry_run** when dispatching the workflow with the currently documented version. Both jobs run and the actual publish step is skipped. Leave it unchecked for a normal release.

The release workflow requires the repository's normal GitHub Actions permissions. It runs only on manual dispatch from main, does not move existing tags or overwrite releases, and uses the repository-scoped automatic token only for publishing. No personal token or paid service is required.
