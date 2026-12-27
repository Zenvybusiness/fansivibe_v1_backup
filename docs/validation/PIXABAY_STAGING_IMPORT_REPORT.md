# Pixabay Staging Import Validation

- Approved records: 8
- Staged assets: 7
- Failed records: 1
- Total staged bytes: 1,699,643
- Failed record: Pixabay ID 10195877 — invalid PNG signature (response Content-Type was image/png).

| Category | Approved | Staged |
| --- | ---: | ---: |
| accessories | 3 | 3 |
| footwear | 3 | 2 |
| hair | 2 | 2 |

All staged files exist, have a valid image MIME type and matching file signature, and match the manifest SHA-256 and byte size. Each maps to an approved seed record. Pixabay ID 10195877 has no staged file. Git does not track any staged file; the staging directory is ignored.

These assets are local validation-only and are not published or connected to Flutter or production Discovery. The next requirement is object storage and database persistence.
