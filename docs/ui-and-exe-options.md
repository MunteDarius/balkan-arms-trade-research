# Desktop UI and Windows executable options

## Recommendation

Build a local-first Windows desktop app in **PySide6**, with the data retrieval and analysis functions kept in a separate Python package. Package the first usable version as a Windows distribution folder using Qt for Python's `pyside6-deploy`; consider its `--mode onefile` option only after the folder build works reliably. Qt for Python documents `pyside6-deploy` as its recommended deployment path and uses Nuitka underneath.

This keeps the app usable without hosting project data online. A single `.exe` is possible, but a folder containing the executable and its runtime files is easier to inspect, troubleshoot, and update. Either form still needs internet access for live Comtrade requests and still needs a valid local API credential for key-backed requests.

## Other options

| Option | Good fit | Trade-offs |
|---|---|---|
| PySide6 + `pyside6-deploy` | Polished native Windows research tool | Larger distribution; package one Windows build per target architecture; must manage Qt licensing and bundled resources |
| Tkinter + PyInstaller | Small, basic utility with a few forms | Ships with Python, but less flexible for rich tables/charts and a polished interface |
| Streamlit | Fast prototype and data exploration in a browser | Runs as a local web app; a desktop `.exe` wrapper adds complexity and browser/runtime behavior |
| CLI + Jupyter | Research and audit trail while methods are changing | Not a guided app; best retained for reproducibility and development |

## Proposed first UI

1. **Data pull:** select reporters, years, HS codes, export/import flow, and preview or authenticated mode. Show record cap, missing reporter-years, and request parameters before saving.
2. **Progress and logs:** run network work outside the UI thread; show progress, retries, errors, and a copyable audit log.
3. **Mirror comparison:** select a downloaded file and produce a comparison table with missing values distinct from zero. Label discrepancies as leads, never findings of diversion.
4. **Source desk:** maintain source URLs, publication/retrieval dates, notes, and report citations.
5. **Export:** save locally as CSV and Markdown. Keep raw source files and credentials local; do not silently upload them.

The app should store data under a user-selected project folder rather than the installation directory, which may be read-only. Keep credentials outside code and outside the public repository; offer a setting that reads an environment variable or Windows Credential Manager.

## Packaging and release sequence

1. Separate API/data logic from command-line entry points so both CLI and UI call the same functions.
2. Build the UI and run it from the existing Python environment.
3. Make a Windows standalone-folder build and verify it on a clean Windows account or machine without Python installed.
4. Only then compare the single-file build for startup time, size, and antivirus/SmartScreen behavior.
5. Add versioning, a license inventory, a source-data reuse review, and signed releases if distributing beyond the project owner.

Packaging bundles Python and dependencies; it does not make source data redistributable or remove API terms. UN Comtrade's usage agreement restricts redistribution/publication of database material except where expressly permitted. Do not ship the downloaded Comtrade CSVs or PDFs inside a public executable without checking their reuse terms and permissions.

## Sources

- [Qt for Python deployment overview](https://doc.qt.io/qtforpython-6/deployment/index.html)
- [Qt for Python `pyside6-deploy`](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html)
- [PyInstaller operating modes](https://pyinstaller.org/en/stable/operating-mode.html)
- [Streamlit deployment documentation](https://docs.streamlit.io/deploy)
- [UN Comtrade license agreement](https://comtrade.un.org/en/license-agreement)
