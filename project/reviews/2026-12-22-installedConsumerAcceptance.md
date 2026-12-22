# Installed consumer acceptance

## Scope and isolation

REQ-031 acceptance against commit `65a4da8013872f1eb747828cef7acd6ee14908f1`
(0.11a3), using tracked regular files from each consumer HEAD. Snapshots excluded
untracked files and symlinks; application commands, media scans, mail access,
remote sync and deployment were not run. All mutations were under
`/tmp/ompr-011-acceptance`. The original OMPR checkout and its existing edits
were preserved; development continued on release/0.11 in an isolated checkout.

Built with `python -m build --no-isolation`: the default build creates the sdist,
then builds the wheel from that sdist. Installed the wheel and declared runtime
dependencies in a fresh venv without access to checkout imports. Invoked the
installed CLI dispatcher outside the source tree, substituting only
`Path.home()` with a temporary directory to keep logs away from personal data.
No environment variables naming the user's home were changed.

## Results

Every snapshot passed read-only preview, confirmed update, check, and confirmed
repeat update. File hashes and modification times were unchanged by preview and
repeat update. Check reported zero failures and warnings. Independently updated
source snapshots produced the same substantive managed guidance as the wheel.

| Consumer | Source commit | Preview/update/check | Repeat unchanged | Source/wheel parity |
| --- | --- | --- | --- | --- |
| organiseMyConda | `8d15c3dfce982bb1c91bf3f75a3cec4bf71e28a5` | Pass | Pass | Pass |
| organiseMyVideo | `3d91e6ea76356e306707ed512f8b20ce6bfcda57` | Pass | Pass | Pass |
| organiseMediaStudio | `73f04a2ffdc0ef8354a08ac583cedf51470ee60f` | Pass | Pass | Pass |
| organiseMyPhotos | `0dbeee492579094d614a4e634f9f4d76e674e939` | Pass | Pass | Pass |
| mailAgent | `73e15656357d5afeaccb64f441c5e50b5ae3dfe2` | Pass | Pass | Pass |
| hwfcWebsite | `b3b0c9dbc01aad718372f6eb347f0f6152e0e218` | Pass | Pass | Pass |
| OutdatedItemCleaner | `97490550be8731104a26b851fd3db49244f7f65f` | Pass | Pass | Pass |

## Ownership and role review

Existing README, additional instructions, application source, requirement records,
ADRs, hosting details and schema exceptions were preserved. The Photos and
mailAgent requirement indexes changed only within `OMP-PROMPT-INDEX` markers:
Photos normalised generated link labels; mailAgent added an existing prompt.
These are intended managed changes, not project-owned content replacement.
Project YAML updates only added the existing runtime preference where absent.
No tracked files were removed.

The addon received role-specific guidance and no Python package, pyproject,
runtime or stylesheet. The existing stylesheet ownership policy was retained.
The automated sdist/wheel integration test additionally covers missing managed
files, opt-in runtime, custom stylesheet preservation, actual sync execution
with a simulated GitHub boundary, and repeated update/sync. Consumer application
tests were not run: this review accepts managed deployment, not consumer-domain
behaviour or adoption of future requirements.

## CI and suite impact

[GitHub Actions run 226](https://github.com/Glawster/organiseMyProjects/actions/runs/51044505770)
passed on 0.11a3. OMPR owns all changes. OMS, OMV and OMP received matching
managed guidance in isolated copies with domain code preserved. Consumer tests
and production deployment remain separate release/adoption obligations.
