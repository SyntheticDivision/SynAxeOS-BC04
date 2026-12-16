#!/usr/bin/env python3
"""Bring the GitHub mirror up to date with GitLab, once GitHub works again.

    python tools/mirror_github.py               # report only, changes nothing
    python tools/mirror_github.py --apply       # push and publish what is missing
    python tools/mirror_github.py --apply --pages   # ...and the flasher branch

The SerpentXSF GitHub account was suspended on 2026-12-06. Work carried on at
gitlab.com/decentralized-mining. If the account comes back, this copies
everything published since then across, unchanged:

1. main, and every tag GitLab has, pushed to the `github` remote. Never
   forced: if GitHub's main has commits GitLab's does not, or GitHub has
   a tag GitLab does not or at a different commit, that is a divergence a
   person has to look at, and this stops and says so. Releases that only
   GitHub has are left alone: the ones from before the move are expected.
2. Every GitLab release GitHub does not have, oldest first, with the same
   title, notes and files. Each file is downloaded from the GitLab package
   registry and checked against the sha256 the registry recorded and against
   the release's own SHA256SUMS before it is uploaded, and a file missing
   from either stops it. Nothing is rebuilt, so the GitHub copy is
   byte-for-byte the GitLab release.
3. With --pages, the gh-pages branch (the web flasher) force-pushed, since
   that branch is replaced wholesale on every publish by design.

SOURCE.txt inside each release keeps pointing at GitLab. That is correct:
it names where the source is, and GitLab still has it.

Run it with no arguments first. It only reads, and lists exactly what --apply
would do.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forge  # noqa: E402

ROOT = forge.ROOT


def git(*args, check=True):
    out = subprocess.run(["git"] + list(args), cwd=ROOT,
                         capture_output=True, text=True)
    if check and out.returncode != 0:
        sys.exit("git %s failed: %s" % (" ".join(args),
                                        (out.stderr or out.stdout).strip()))
    return out


def remote_refs(remote, pattern):
    out = git("ls-remote", remote, pattern, check=False)
    if out.returncode != 0:
        return None, (out.stderr or out.stdout).strip()
    refs = {}
    for line in out.stdout.splitlines():
        sha, ref = line.split("\t")
        if ref.endswith("^{}"):
            continue
        refs[ref] = sha
    return refs, None


def is_ancestor(a, b):
    return git("merge-base", "--is-ancestor", a, b, check=False).returncode == 0


def download(url, dest):
    with urllib.request.urlopen(url, timeout=300) as resp, \
            open(dest, "wb") as fh:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)


def main():
    apply = "--apply" in sys.argv
    pages = "--pages" in sys.argv
    for a in sys.argv[1:]:
        if a not in ("--apply", "--pages"):
            sys.exit("unknown option %r (known: --apply, --pages)" % a)

    print("mode: %s" % ("APPLY" if apply else "report only (nothing changes)"))

    # ---- can GitHub be reached at all
    gh_heads, err = remote_refs(forge.GITHUB_REMOTE, "refs/heads/*")
    if gh_heads is None:
        sys.exit("GitHub is still unreachable through the %r remote:\n  %s\n"
                 "Nothing was changed. Run this again once access returns."
                 % (forge.GITHUB_REMOTE, err.splitlines()[0] if err else ""))
    try:
        github = forge.GitHub()
        github.check_available()
        gitlab = forge.GitLab()
        gitlab.check_available()
    except forge.ForgeError as exc:
        sys.exit(str(exc))

    git("fetch", "--quiet", "--tags", forge.GITLAB_REMOTE)
    git("fetch", "--quiet", forge.GITHUB_REMOTE)

    # ---- branches
    pushes = []
    gl_heads, err = remote_refs(forge.GITLAB_REMOTE, "refs/heads/*")
    if gl_heads is None:
        sys.exit("cannot read GitLab branches: %s" % err)
    for branch in ["main"] + (["gh-pages"] if pages else []):
        ref = "refs/heads/" + branch
        src = gl_heads.get(ref)
        dst = gh_heads.get(ref)
        if not src:
            sys.exit("GitLab has no %s" % branch)
        if src == dst:
            print("branch %-9s up to date (%s)" % (branch, src[:12]))
            continue
        if branch == "gh-pages":
            print("branch %-9s %s -> %s (forced: rebuilt on every publish)"
                  % (branch, (dst or "none")[:12], src[:12]))
            pushes.append(["push", "--force", forge.GITHUB_REMOTE,
                           "%s:%s" % (src, ref)])
            continue
        if dst and not is_ancestor(dst, src):
            sys.exit("GitHub's %s (%s) is not an ancestor of GitLab's (%s). "
                     "The two have diverged; look at both before mirroring. "
                     "Nothing was changed." % (branch, dst[:12], src[:12]))
        print("branch %-9s %s -> %s (fast-forward)"
              % (branch, (dst or "none")[:12], src[:12]))
        pushes.append(["push", forge.GITHUB_REMOTE, "%s:%s" % (src, ref)])

    # ---- tags
    gl_tags, err = remote_refs(forge.GITLAB_REMOTE, "refs/tags/*")
    gh_tags, err2 = remote_refs(forge.GITHUB_REMOTE, "refs/tags/*")
    if gl_tags is None or gh_tags is None:
        sys.exit("cannot read tags: %s" % (err or err2))
    new_tags = []
    only_github = sorted(set(gh_tags) - set(gl_tags))
    if only_github:
        sys.exit("GitHub has tag%s GitLab does not: %s. Look at both before "
                 "mirroring. Nothing was changed."
                 % ("" if len(only_github) == 1 else "s",
                    ", ".join(r[10:] for r in only_github)))
    for ref, sha in sorted(gl_tags.items()):
        if ref not in gh_tags:
            new_tags.append(ref)
        elif gh_tags[ref] != sha:
            sys.exit("tag %s differs: GitLab %s, GitHub %s. Tags are never "
                     "moved by this script; resolve it by hand. Nothing was "
                     "changed." % (ref[10:], sha[:12], gh_tags[ref][:12]))
    print("tags: %d to push%s" % (len(new_tags),
                                  (" (" + ", ".join(r[10:] for r in new_tags) + ")")
                                  if new_tags else ""))
    if new_tags:
        pushes.append(["push", forge.GITHUB_REMOTE] + new_tags)

    # ---- releases
    gl_releases = [r for r in gitlab.releases() if not r.get("upcoming_release")]
    gh_released = github.released_tags()
    missing = [r for r in reversed(gl_releases)       # oldest first
               if r["tag_name"] not in gh_released]
    newest = gl_releases[0]["tag_name"] if gl_releases else None
    for r in gl_releases:
        if gh_released.get(r["tag_name"]):
            sys.exit("%s is a DRAFT on GitHub. Publish or delete it there "
                     "first. Nothing was changed." % r["tag_name"])
    print("releases: %d on GitLab, %d missing on GitHub%s"
          % (len(gl_releases), len(missing),
             (" (" + ", ".join(r["tag_name"] for r in missing) + ")")
             if missing else ""))

    if not apply:
        print("\nreport only. Run with --apply to do the above.")
        return

    for args in pushes:
        print("  $ git " + " ".join(args))
        git(*args)

    for r in missing:
        tag = r["tag_name"]
        print("\n=== %s ===" % tag)
        sha = forge.remote_tag_commit(forge.GITLAB_REMOTE, tag)
        version = tag.lstrip("v")
        stored = gitlab.package_files(version)
        work = tempfile.mkdtemp(prefix="mirror-%s-" % version)
        paths = []
        for link in r["assets"]["links"]:
            name = link["name"]
            dest = os.path.join(work, name)
            download(link.get("direct_asset_url") or link["url"], dest)
            got = forge.sha256_file(dest)
            want = stored.get(name)
            # Fail closed: a file the registry has no record of is not
            # verified by it, so it is a stop, not a pass.
            if not want:
                sys.exit("%s is linked from %s but the package registry has "
                         "no record of it. Stopped before publishing %s."
                         % (name, tag, tag))
            if got not in want:
                sys.exit("%s downloaded as %s; the registry recorded %s. "
                         "Stopped before publishing %s."
                         % (name, got, sorted(want), tag))
            paths.append(dest)
        sums = os.path.join(work, "SHA256SUMS")
        if not os.path.isfile(sums):
            sys.exit("%s has no SHA256SUMS. Stopped before publishing it."
                     % tag)
        listed = {}
        with open(sums, encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) == 2:
                    listed[parts[1].lstrip("*")] = parts[0]
        for p in paths:
            name = os.path.basename(p)
            if name == "SHA256SUMS":
                continue
            if name not in listed:
                sys.exit("%s is not listed in SHA256SUMS. Stopped before "
                         "publishing %s." % (name, tag))
            if forge.sha256_file(p) != listed[name]:
                sys.exit("%s does not match SHA256SUMS. Stopped before "
                         "publishing %s." % (name, tag))
        notes = os.path.join(work, "notes.md")
        with open(notes, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(r.get("description") or "")
        try:
            github.create_release(tag, sha, r["name"], notes, paths,
                                  latest=(tag == newest))
        except forge.ForgeError as exc:
            sys.exit("%s: %s" % (tag, exc))

    print("\nGitHub mirror is up to date.")


if __name__ == "__main__":
    main()
