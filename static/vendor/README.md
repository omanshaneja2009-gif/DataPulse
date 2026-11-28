# Frontend Vendor Assets

This folder contains locally bundled third-party frontend assets used by DataPulse.

- `chart.js` — Chart.js, used by the dashboard for charts and data visualisations.

Keeping the library local allows the dashboard to load this dependency from the project rather than relying on a runtime CDN request. The application interface that uses these assets is in the parent [static folder](../README.md).
