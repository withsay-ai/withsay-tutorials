# Version history

`pins.json` holds the exact revisions. A lesson names one core commit from it. Only pushed commits are pinned.

| Core | Docs | Examples | Bench | Note |
| --- | --- | --- | --- | --- |
| `ddb6a9a88d37903374d2346796aa3167f09b12cc` | `bce6703105941f7a6087db0c9c4a32fb9ea2d41e` | `06e92508c8ea13b33e70652aaf2029796498d8ac` | `9033e8054005a18c72ac5de3a579bd1d747241c0` | First pin |
| `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3` | `37f9ba81380376a4d85fc7a24018be66b53c9d23` | `1dd3cd5743e81f93abcb779710300218b03a63fd` | `9468329ec1ae7809edca7b93999afc7925267198` | Sandbox kill fix; before v0.1.0 |

## Setup requirements

- A checkout of the pinned core with its submodules, detached at the pinned commits.
- A `withsay` binary built from that checkout with Rust 1.95 or newer.
- Python 3.12. TypeScript lessons need Node 22.18 or newer, and npm. CI uses Node 22.

## Deprecations

None.
