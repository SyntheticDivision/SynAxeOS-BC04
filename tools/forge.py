#!/usr/bin/env python3
"""Where releases are published: GitLab first, GitHub as an optional mirror.

Used by ship.py (cut a release) and mirror_github.py (copy releases to GitHub
after the fact). Nothing here builds or packages anything; it only answers
"is this tag already released there" and "publish these files under it".

Why two places
--------------
The SerpentXSF GitHub account was suspended on 2026-12-06 and took the
releases page, the web flasher and the update check with it. The project now
lives at gitlab.com/decentralized-mining, which is where every link, the
flasher and the miner's own update check point. GitHub is kept as a second
copy, so that if the account comes back, anything released in the meantime
can be put there too without rebuilding a thing.

How a GitLab release is published
---------------------------------
Files go to the project's generic package registry, one package version per
release, and the release carries *links* to them. Not `glab release create`
with files: that uploads through the project's markdown attachments, a path
any signed-in user can write to, so a link to it proves nothing about who put
the file there. Package registry writes need Developer access.

Each file's sha256 is checked twice: the registry reports what it stored, and
that must equal the local file. A release is only created once every file
has arrived intact.

Tags
----
Both forges create the tag from the release request when it does not exist,
and both silently use an EXISTING tag when it does -- ignoring the commit the
request named. A stale tag left by an aborted attempt would bind the release
to the wrong source, which is the 2.0.21 defect again. So the tag is checked
on the remote first: absent, or already pointing at the commit being shipped.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GITLAB_PATH = "decentralized-mining/StayOpen-Miner-Firmware"
# The numeric id is what the package registry URLs carry. Checked against the
# path on every use, so a renamed or recreated project fails loudly instead of
# publishing somewhere else.
GITLAB_PROJECT_ID = 89953792
GITLAB_PACKAGE = "stay-open"

GITHUB_REPO = "SerpentXSF/StayOpen-Miner-Firmware"

# The remotes these correspond to in this clone.
GITLAB_REMOTE = "origin"
GITHUB_REMOTE = "github"


class ForgeError(Exception):
    pass


class ReleaseUnverified(ForgeError):
    """The release was created, or may have been, and could not be confirmed.

    Distinct from ForgeError because the caller must not report it as
    "nothing was published". created is True when the release is known to
    exist, None when the create request failed and the read-back could not
    say either way."""

    def __init__(self, msg, created=True):
        super().__init__(msg)
        self.created = created


def after_failed_create(forge, tag, exc):
    """Decide what a create request that reported failure actually did.

    A failed request is not proof that nothing was created: the server can
    commit the release and the connection drop before the answer arrives.
    Reporting that as "nothing was published" sent the re-run into "already
    released" with no explanation. So read the release list back first.

    Returns normally when the release exists and is published: the caller
    then verifies it like any other, and the run can finish. A GitHub draft
    is not a release -- `gh release create` drafts, uploads, then publishes,
    and a failed upload can leave the draft -- so that is its own error.
    Raises ReleaseUnverified(created=None) when the list cannot be read, and
    re-raises the original error when the release is definitely absent."""
    try:
        existing = forge.released_tags()
        present = tag in existing
        draft = bool(isinstance(existing, dict) and existing.get(tag))
    except (ForgeError, ValueError, KeyError, TypeError) as again:
        # ValueError: a reply that is not JSON; KeyError/TypeError: one that
        # is JSON of the wrong shape. Any of them leaves the answer unknown.
        raise ReleaseUnverified(
            "the create request failed (%s) and the release list could not "
            "be read back (%s), so whether %s exists is unknown"
            % (exc, again, tag), created=None)
    if draft:
        raise ForgeError(
            "the create request failed (%s) and left %s as a DRAFT on %s. "
            "Nothing was published there; delete the draft before re-running."
            % (exc, tag, forge.name))
    if present:
        print("  %s: the create request reported failure (%s), but %s exists; "
              "verifying it" % (forge.name, exc, tag))
        return
    raise exc


def split_remote_url(url):
    """(host, path) of a git remote URL, lowercased, or (None, None).

    Handles scheme://[user@]host[:port]/path and the scp-like
    [user@]host:path. The path loses a trailing slash and .git."""
    url = url.strip()
    if "://" in url:
        parsed = urllib.parse.urlsplit(url)
        host, path = parsed.hostname, parsed.path
    elif ":" in url and "/" not in url.split(":", 1)[0]:
        host, path = url.split(":", 1)
        host = host.rsplit("@", 1)[-1]
    else:
        return None, None
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    return (host or "").lower() or None, path.lower()


def check_remote_url(remote, host, path, cwd=ROOT):
    """Refuse when a remote is not the repository it is assumed to be.

    The remotes are trusted by name: origin is taken to be GitLab and github
    to be GitHub, and the source-is-public and tag checks ask them. In a clone
    where origin points somewhere else, those checks would pass against the
    wrong host.

    The host must match exactly and so must the whole path. This was a
    suffix match on the URL, which accepted the right path on any host and
    any path merely ending in the right one (evil-decentralized-mining/...).
    The push URL is checked as well, since it can differ from the fetch URL
    and is where the commits actually go."""
    for args, what in ((["get-url"], "fetch"), (["get-url", "--push"], "push")):
        out = subprocess.run(["git", "remote"] + args + [remote], cwd=cwd,
                             capture_output=True, text=True)
        url = out.stdout.strip()
        if out.returncode != 0 or not url:
            raise ForgeError("this clone has no %r remote" % remote)
        got_host, got_path = split_remote_url(url)
        if got_host != host.lower() or got_path != path.lower():
            raise ForgeError("remote %r %s URL is %s, expected %s/%s"
                             % (remote, what, url, host, path))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def remote_tag_commit(remote, tag, cwd=ROOT):
    """The commit a tag names on a remote, None if absent. Raises if the
    remote cannot be asked -- "could not ask" is not "no such tag"."""
    out = subprocess.run(
        ["git", "ls-remote", "--tags", remote,
         "refs/tags/%s" % tag, "refs/tags/%s^{}" % tag],
        cwd=cwd, capture_output=True, text=True)
    if out.returncode != 0:
        raise ForgeError("cannot list tags on %s: %s"
                         % (remote, out.stderr.strip() or "(no output)"))
    refs = dict(reversed(line.split("\t")) for line in out.stdout.splitlines()
                if "\t" in line)
    # An annotated tag lists the tag object and, with ^{}, the commit.
    return refs.get("refs/tags/%s^{}" % tag) or refs.get("refs/tags/%s" % tag)


def check_tag_free_or_at(remote, tag, sha, cwd=ROOT):
    have = remote_tag_commit(remote, tag, cwd)
    if have and have != sha:
        raise ForgeError(
            "%s already has tag %s at %s, not %s. A release request names a "
            "commit, but an existing tag wins over it, so this release would "
            "describe the wrong source. Delete the stale tag on %s or bump "
            "the version." % (remote, tag, have[:12], sha[:12], remote))


# --------------------------------------------------------------------------
# GitLab


def glab_exe():
    found = shutil.which("glab")
    if found:
        return found
    guess = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs",
                         "glab", "glab.exe")
    if os.path.isfile(guess):
        return guess
    raise ForgeError("glab is not installed or not on PATH")


class GitLab:
    name = "GitLab"
    remote = GITLAB_REMOTE

    def __init__(self, project_id=GITLAB_PROJECT_ID, path=GITLAB_PATH,
                 package=GITLAB_PACKAGE):
        self.id = project_id
        self.path = path
        self.package = package
        self.exe = glab_exe()

    def api(self, endpoint, method="GET", body=None, upload=None):
        args = [self.exe, "api", "--method", method]
        tmp = None
        try:
            if body is not None:
                fd, tmp = tempfile.mkstemp(suffix=".json")
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(body, fh)
                args += ["-H", "Content-Type: application/json",
                         "--input", tmp]
            elif upload is not None:
                args += ["-H", "Content-Type: application/octet-stream",
                         "--input", upload]
            out = subprocess.run(args + [endpoint], cwd=ROOT,
                                 capture_output=True)
        finally:
            if tmp:
                os.unlink(tmp)
        if out.returncode != 0:
            raise ForgeError("GitLab %s %s failed: %s" % (
                method, endpoint.split("?")[0],
                (out.stderr or out.stdout).decode(errors="replace").strip()))
        text = out.stdout.decode(errors="replace").strip()
        return json.loads(text) if text else None

    def pages(self, endpoint):
        sep = "&" if "?" in endpoint else "?"
        page, items = 1, []
        while True:
            got = self.api("%s%sper_page=100&page=%d" % (endpoint, sep, page))
            items += got or []
            if not got or len(got) < 100:
                return items
            page += 1

    def check_available(self):
        """Reachable, logged in, the id still names the expected path, and
        the remote of that name points at it."""
        check_remote_url(self.remote, "gitlab.com", self.path)
        proj = self.api("projects/%d" % self.id)
        if proj.get("path_with_namespace") != self.path:
            raise ForgeError(
                "GitLab project %d is %r, expected %r -- refusing to publish "
                "into it" % (self.id, proj.get("path_with_namespace"),
                             self.path))
        return proj

    def releases(self):
        """Every release, newest first, as GitLab returns them."""
        return self.pages("projects/%d/releases" % self.id)

    def released_tags(self):
        return {r["tag_name"] for r in self.releases()}

    def package_url(self, version, filename):
        return ("https://gitlab.com/api/v4/projects/%d/packages/generic/%s/%s/%s"
                % (self.id, self.package, version,
                   urllib.parse.quote(filename)))

    def package_files(self, version):
        """{filename: sha256} already stored under this package version."""
        pkgs = self.api("projects/%d/packages?package_type=generic"
                        "&package_name=%s&package_version=%s"
                        % (self.id, self.package, urllib.parse.quote(version)))
        files = {}
        for pkg in pkgs or []:
            if pkg.get("name") != self.package or pkg.get("version") != version:
                continue
            for f in self.pages("projects/%d/packages/%d/package_files"
                                % (self.id, pkg["id"])):
                files.setdefault(f["file_name"], set()).add(f.get("file_sha256"))
        return files

    def plan_uploads(self, version, paths):
        """Which files still need uploading. Refuses when the registry
        already holds a DIFFERENT file under one of these names: that is
        leftover from another build, and a release would link whichever one
        GitLab serves."""
        stored = self.package_files(version)
        todo = []
        for p in paths:
            name = os.path.basename(p)
            local = sha256_file(p)
            have = stored.get(name, set())
            if have - {local}:
                raise ForgeError(
                    "the package registry already holds a different %s under "
                    "%s %s. Delete that package version in GitLab (Deploy > "
                    "Package registry) or bump the version -- never publish "
                    "two files under one name." % (name, self.package, version))
            if local not in have:
                todo.append(p)
        return todo

    def upload(self, version, path):
        name = os.path.basename(path)
        local = sha256_file(path)
        got = self.api("projects/%d/packages/generic/%s/%s/%s?select=package_file"
                       % (self.id, self.package, urllib.parse.quote(version),
                          urllib.parse.quote(name)),
                       method="PUT", upload=path)
        if not got or got.get("file_sha256") != local:
            raise ForgeError("%s arrived as %s, expected %s" % (
                name, (got or {}).get("file_sha256"), local))
        print("  uploaded %s (sha256 verified)" % name)

    def create_release(self, tag, sha, title, notes_file, paths, version,
                       released_at=None):
        check_tag_free_or_at(self.remote, tag, sha)
        for p in self.plan_uploads(version, paths):
            self.upload(version, p)
        with open(notes_file, encoding="utf-8") as fh:
            notes = fh.read()
        body = {
            "tag_name": tag,
            "ref": sha,
            "name": title,
            "description": notes,
            "assets": {"links": [
                {"name": os.path.basename(p),
                 "url": self.package_url(version, os.path.basename(p)),
                 "direct_asset_path": "/" + os.path.basename(p),
                 "link_type": "package" if p.endswith(".bin") else "other"}
                for p in paths]},
        }
        if released_at:
            body["released_at"] = released_at
        try:
            self.api("projects/%d/releases" % self.id, method="POST",
                     body=body)
        except ForgeError as exc:
            after_failed_create(self, tag, exc)
        try:
            self.verify_release(tag, sha, [os.path.basename(p) for p in paths])
        except ForgeError as exc:
            raise ReleaseUnverified(str(exc))

    def verify_release(self, tag, sha, names):
        rel = self.api("projects/%d/releases/%s"
                       % (self.id, urllib.parse.quote(tag, safe="")))
        commit = (rel.get("commit") or {}).get("id")
        linked = sorted(l["name"] for l in rel["assets"]["links"])
        if commit != sha:
            raise ForgeError("release %s is on %s, expected %s"
                             % (tag, commit, sha))
        if linked != sorted(names):
            raise ForgeError("release %s links %s, expected %s"
                             % (tag, linked, sorted(names)))
        print("  GitLab release %s verified: commit %s, %d files"
              % (tag, sha[:12], len(names)))


# --------------------------------------------------------------------------
# GitHub


class GitHub:
    name = "GitHub"
    remote = GITHUB_REMOTE

    def __init__(self, repo=GITHUB_REPO):
        self.repo = repo
        if not shutil.which("gh"):
            raise ForgeError("gh is not installed or not on PATH")

    def gh(self, *args, check=True):
        out = subprocess.run(["gh"] + list(args), cwd=ROOT,
                             capture_output=True, text=True)
        if check and out.returncode != 0:
            raise ForgeError("gh %s failed: %s" % (
                args[0], (out.stderr or out.stdout).strip()))
        return out

    def check_available(self):
        check_remote_url(self.remote, "github.com", self.repo)
        out = self.gh("api", "repos/%s" % self.repo, check=False)
        if out.returncode != 0:
            raise ForgeError(
                "GitHub cannot be reached for %s (%s). The account was "
                "suspended on 2026-12-06; if it still is, publish without "
                "--github and run tools/mirror_github.py once access returns."
                % (self.repo, (out.stderr or out.stdout).strip()[:200]))

    def released_tags(self):
        """{tag: is_draft}. A draft holds the name without the tag, and
        `gh release create` refuses a name a draft has claimed."""
        out = self.gh("release", "list", "--repo", self.repo, "--limit",
                      "1000", "--json", "tagName,isDraft")
        return {r["tagName"]: bool(r.get("isDraft"))
                for r in json.loads(out.stdout or "[]")}

    def create_release(self, tag, sha, title, notes_file, paths, latest=None):
        check_tag_free_or_at(self.remote, tag, sha)
        args = ["release", "create", tag, "--repo", self.repo,
                "--target", sha, "--title", title, "--notes-file", notes_file]
        if latest is not None:
            args.append("--latest=%s" % ("true" if latest else "false"))
        try:
            self.gh(*(args + list(paths)))
        except ForgeError as exc:
            after_failed_create(self, tag, exc)
        try:
            self.verify_release(tag, [os.path.basename(p) for p in paths])
        except ForgeError as exc:
            raise ReleaseUnverified(str(exc))

    def verify_release(self, tag, names):
        out = self.gh("release", "view", tag, "--repo", self.repo,
                      "--json", "assets,isDraft")
        rel = json.loads(out.stdout)
        got = sorted(a["name"] for a in rel["assets"])
        if rel.get("isDraft") or got != sorted(names):
            raise ForgeError("GitHub release %s holds %s (draft=%s), "
                             "expected %s" % (tag, got, rel.get("isDraft"),
                                              sorted(names)))
        print("  GitHub release %s verified: %d files" % (tag, len(names)))


if __name__ == "__main__":
    # A read-only status check of both places.
    for cls in (GitLab, GitHub):
        try:
            forge = cls()
            forge.check_available()
            tags = forge.released_tags()
            print("%s: reachable, %d releases" % (cls.name, len(tags)))
        except ForgeError as exc:
            print("%s: %s" % (cls.name, exc))
    sys.exit(0)
