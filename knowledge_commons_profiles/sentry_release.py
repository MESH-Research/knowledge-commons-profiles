"""
The name under which a build reports itself to Sentry.

Both sides of a deploy have to agree on this name exactly: the running app
tags every event with it, and CI registers the release, its commits and the
deploy under it. So both get it from here. CI runs this file as a script
with the system Python, which is why it imports nothing beyond the standard
library and the version file.
"""

import sys

from knowledge_commons_profiles.__version__ import VERSION

# Sentry's "package@version+build" form, which lets it show and order
# releases by version number.
PACKAGE = "kc-profiles"

# The version alone is not unique: commits that do not warrant a version
# bump are still deployed, so the build part carries the commit.
SHORT_SHA_LENGTH = 7

# What GIT_SHA holds in an image that was not built by CI.
UNKNOWN_SHA = "unknown"


def sentry_release(git_sha: str | None, version: str = VERSION) -> str | None:
    """
    Name the release for the build made from a commit, for example
    "kc-profiles@4.73.1+ccdc4a0".

    Returns None when the commit is not known (local development, tests),
    so that such events are not filed under a release that was never built.
    """
    if not git_sha or git_sha == UNKNOWN_SHA:
        return None

    return f"{PACKAGE}@{version}+{git_sha[:SHORT_SHA_LENGTH]}"


def main(argv: list[str] | None = None) -> int:
    """
    Print the release name for the commit SHA given as the only argument.
    """
    args = sys.argv[1:] if argv is None else argv
    release = sentry_release(args[0]) if len(args) == 1 else None

    if release is None:
        sys.stderr.write(
            "usage: python -m knowledge_commons_profiles.sentry_release "
            "<git sha>\n"
        )
        return 1

    sys.stdout.write(f"{release}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
