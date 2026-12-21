# FloodScope v1.0.0 release checklist

See the [release verification](FLOWSCOPE_GITHUB_FINAL_REPORT.md) for the latest recorded checks. Earlier development reports are retained as historical evidence.

- [x] Review existing history, author identity, local work, screenshots, compact derived reports, source attribution and blueprint; keep credentials, private notes, generated products and caches out of the release. Owner authorized publication of project-owned assets and existing history.
- [x] Preserve the original Git history and reviewed historical research evidence.
- [x] Run Python and Node suites using the exact public boundary and no private provider data; check API startup, exports, browser navigation at desktop/mobile sizes, and links.
- [x] State that no software license has been selected. Provider conditions remain separate from software licensing.
- [ ] Confirm remote authorization and unchanged baseline immediately before a non-force push; verify the exact remote SHA.
- [ ] Verify hosted GitHub Actions for that SHA. Local tests do not establish hosted CI success.

## Scientific scope

Only August 2022 rainfall was processed historically. The original TIFF was not present in the supplied snapshot; two genuine SRTM tiles (N34E072 and N35E072), HydroRIVERS Asia and independently validated local flood labels remain unavailable. This descriptive historical analysis supports no operational forecast, official warning or operational alert. The study area is provisional Swat (2019). One month cannot establish an annual total, trend or anomaly baseline. Keep combined terrain and drainage analysis and validated susceptibility claims out of scope.

## Safe publication

After review, fetch the current branch and compare histories. If there is unexpected remote work, stop and review it rather than resetting or force-pushing. Use the owner's authenticated GitHub session.

~~~bash
git status -sb
git fetch origin master
git log --oneline origin/master..HEAD
git merge-base --is-ancestor origin/master HEAD
git push origin master:master
git ls-remote --exit-code origin refs/heads/master
git rev-parse HEAD
~~~

Only push after the ancestry check succeeds and the remote matches the reviewed baseline. Match the two reported SHAs after pushing.
