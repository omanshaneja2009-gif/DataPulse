# Static Frontend

This folder contains the browser-facing interface served by the Flask application.

## Files

| File | Responsibility |
|---|---|
| `index.html` | Dashboard page structure |
| `index.css` | Dashboard styling |
| `app.js` | Dashboard-side JavaScript |
| `uploaddata.html` | CSV upload page structure |
| `uploaddata.css` | Upload page styling |
| `uploaddata.js` | Upload page interactions |
| `vendor/` | Locally bundled third-party frontend library files |

The Flask application in the repository root serves and connects these frontend assets to the processing pipeline. To run the full app, follow the root [README](../README.md).
