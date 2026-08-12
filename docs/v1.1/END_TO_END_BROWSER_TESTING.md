# End-to-End Browser Testing

`scripts/e2e_v110_rc.py` starts the exact FastAPI/React application, opens a real Chromium browser, navigates to Design Studio and invokes the same **Run complete no-code session** button available to a scientist.

The test requires:

- React shell rendered;
- Design Studio navigation successful;
- complete no-code workflow launched;
- `CANDIDATE_FROZEN` rendered;
- Pareto workspace present;
- five gallery images loaded with non-zero image dimensions;
- evidence viewer present;
- provenance/performance section present;
- no JavaScript page errors.

The release build records its result under `reports/v1.1/rc/browser_e2e.json` and saves a full-page screenshot for audit. Browser execution is a release-build test and is not required for normal end users.
