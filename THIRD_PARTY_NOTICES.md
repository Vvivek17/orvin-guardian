# Third-party dependencies

The application uses independently maintained packages; their original licenses and notices continue to apply. This notice is not a replacement for installed dependency license files.

- React and React DOM — Meta Platforms and contributors; MIT.
- Lucide icons / lucide-react — Lucide contributors; ISC. Icon package license is preserved in the bundled notices below.
- FastAPI — Sebastián Ramírez and contributors; MIT.
- Starlette, Uvicorn, HTTPX — Encode and contributors; BSD-3-Clause (see installed packages for their full notices).
- Pydantic — Pydantic contributors; MIT.
- python-dotenv — python-dotenv contributors; BSD-3-Clause.
- Vite, its React plugin, TypeScript, esbuild, Rollup, and their transitive build dependencies retain the licenses included in their npm packages and the lockfile-resolved installation.
- pytest and Playwright are optional testing tools, not app runtime services. They retain their own licenses.

The app calls Hindsight, Groq, and GitHub public APIs under the relevant service terms. No Hindsight SDK implementation is bundled; the Python adapter is a small independent HTTP client.

## Lucide ISC license

Copyright (c) for portions of Lucide are held by Cole Bemis, and for other portions by Lucide Contributors.

Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted, provided that the above copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

## Bundled JavaScript production notices

See `docs/WEB_DEPENDENCY_LICENSES.txt` for license text collected from the installed React, React DOM, scheduler, and Lucide packages used in the prebuilt web bundle. Rebuilding with different dependencies may require updating these notices.


## Design comparison attribution

The v2.1 release was informed by a review of https://github.com/AlamNawazSha/orvin-guardian at commit f124d826d868d86f42d3e4d386b8655c70e019ff, including its guided story, factor-oriented review and portable CI-report concepts. No implementation source/assets from that repository are bundled. Its README badge references MIT, but no LICENSE file was present at the pinned commit; resolve permissions/upstream notices before any future source reuse. Independently implemented additions and detailed findings are documented in `docs/REPOSITORY_COMPARISON.md`.
