# OSG JupyterHub Notebook Images

The `osg-jupyterhub` branch defines the notebook images
for OSG's JupyterHub. The images build on the template
in [`htcondor/htc-notebook`](https://github.com/htcondor/htc-notebook),
called "upstream" in this document.

The branches in this fork are:

| Branch | Contents |
| --- | --- |
| `osg-jupyterhub` | Upstream plus the OSG additions |
| `archive/master` | OSG work from before 2026-11, when it lived on `master` |
| `master` | A copy of upstream's `master`, with no OSG changes |

The release tags `1.0.0` through `4.7.0` predate this branch.
Tags `1.4.0` through `4.7.0` point into `archive/master`. No branch
contains the commits that tags `1.0.0` through `1.3.0` point to.

## Layout

This branch does not modify upstream's files. Merges from upstream
therefore normally apply without conflicts.

| Path | Purpose |
| --- | --- |
| `osg/BASE_IMAGES.txt` | Jupyter Docker Stacks images to build on |
| `osg/Dockerfile` | Instructions appended to every image |
| `osg/rstudio/Dockerfile` | Instructions appended to the datascience image |
| `osg/files/` | Files added to every build context |
| `osg/docker-bake.hcl` | Build definitions for `docker buildx bake` |
| `osg/make.py` | Generator for `osg/notebooks/` |
| `osg/notebooks/` | Generated build contexts, one per image |
| `.github/workflows/build.yml` | CI that builds and pushes the images |
| `.github/dependabot.yml` | Dependabot configuration for the actions in CI |

`osg/make.py` writes each `Dockerfile` by concatenating
upstream's `template/Dockerfile` and `osg/Dockerfile`.
For the datascience image, it also appends `osg/rstudio/Dockerfile`.
Each build context also contains the files from `osg/files/`
and from upstream's `template/`, except for `template/hooks/`.
Only Docker Hub uses those hooks.

The base image tags pin `hub-X.Y.Z` to match the version of JupyterHub
that OSG runs.

## Making Changes

1. Edit the files in `osg/`, except for `osg/notebooks/`.
2. Run `python3 osg/make.py`.
3. Commit the changes, including those in `osg/notebooks/`.

CI fails when `osg/notebooks/` does not match the output
of `osg/make.py`.

Do not edit upstream's files on this branch. Doing so can cause
conflicts when merging from upstream. Propose such changes
upstream instead.

`osg/make.py` exits with an error when a file in `osg/files/` has
the same path as a file in `template/`. Otherwise, the file
from `osg/files/` would replace upstream's file in the build context.

## Merging from Upstream

A new clone has no `upstream` remote and no local `master` branch.
Create them before the first merge:

```bash
git remote add upstream https://github.com/htcondor/htc-notebook.git
git switch --track origin/master
```

To merge from upstream:

```bash
git fetch upstream
git switch master
git merge --ff-only upstream/master
git push origin master

git switch osg-jupyterhub
git merge --no-commit master
python3 osg/make.py
git add osg/notebooks
git commit
```

Then check that these assumptions still hold:

- Upstream's entrypoint is `/.entrypoint.sh`, and it ends by running
  its arguments. `osg/files/osg-entrypoint.sh` relies on both.
- Upstream's template configures the HTCondor repository.
  `osg/Dockerfile` installs Pelican from it.
- HTCondor's local credmon runs under `/usr/bin/python3`.
  `osg/Dockerfile` installs `scitokens` for that Python. The build fails
  if that Python cannot import the local credmon.

## Builds and Releases

CI first checks that `osg/notebooks/` is up to date.
Except for a Git tag, it then builds each image on a separate runner,
using `osg/docker-bake.hcl`. Once every build succeeds, CI tags
the images.

CI builds the images only for `amd64`. To also build for `arm64`,
add `arm64` to `ARCHS` in `.github/workflows/build.yml`. CI then builds
the minimal image for both architectures and gives both builds
the same tags.

The other images remain `amd64` only. The datascience image includes
RStudio Server, which has no stable release for `arm64`.
The CUDA variants of the pytorch and tensorflow base images support
only `amd64`.

CI pushes the images to `hub.osg-htc.org/osg-jupyterhub/<image>`
with these tags:

| Event | Image tags |
| --- | --- |
| Push to `osg-jupyterhub` | `latest` and `sha-<commit>`, with the full commit ID |
| Push of a Git tag such as `4.8.0` | The Git tag, added to the images tagged `sha-<commit>` |
| Pull request to `osg-jupyterhub` | None; CI builds the images but does not push them |

A push to `osg-jupyterhub` runs CI only when it changes `osg/`,
`template/`, or `.github/workflows/build.yml`. A Git tag runs CI
only when it starts with two numbers separated by a period.

CI allows one run at a time for each branch or Git tag. A new run waits
for the running one, so an older push cannot replace the images
that a newer push tagged `latest`. A new run also replaces any run
that is waiting, so CI does not build that run's commit.

A rerun of the workflow builds the same commit as the original run.
A rerun for an older push therefore replaces the images tagged `latest`
with older images.

A manual run of the workflow pushes the same tags as a push
of the branch or Git tag that it runs on. A manual run on a Git tag
does not require the Git tag to start with two numbers. A manual run
on a branch other than `osg-jupyterhub` builds the images but does not
push them.

A Git tag does not rebuild the images, since a rebuild can install
newer packages. CI instead adds the Git tag to the images tagged
`sha-<commit>` for the tagged commit. If any of them is missing,
CI tags none of the images.

To release a commit, push it to `osg-jupyterhub`. Then test the images
tagged `sha-<commit>`, since the next push can replace the images
tagged `latest`. Finally, tag the commit with the next version number
after the newest release tag, and push the tag.

The release fails if CI has not pushed images for the tagged commit.
These are the usual causes:

- The build of the tagged commit failed or has not finished.
- CI did not build the tagged commit. CI builds only the newest commit
  of each push to `osg-jupyterhub`, and only when the push changes
  the paths that run CI.
- A newer push to `osg-jupyterhub` replaced the waiting run
  for the tagged commit.

If the tagged commit is the newest commit on `osg-jupyterhub`,
a manual run on that branch builds it. Otherwise, a rerun
of a failed or canceled run for the tagged commit builds it. The rerun
also replaces the images tagged `latest` with older images.

To retry the release, rerun the failed job once CI has pushed images
for the tagged commit.

## Testing Locally

```bash
python3 osg/make.py
docker build -t htc-minimal-notebook:test osg/notebooks/htc-minimal-notebook
docker run -it --rm htc-minimal-notebook:test bash
```

To build an `amd64` image on an `arm64` host, pass
`--platform linux/amd64` to `docker build`.

To build an image as CI does, use `osg/docker-bake.hcl`. The image's tag
ends with its architecture:

```bash
IMAGES_TO_BUILD=htc-minimal-notebook TAG=test docker buildx bake -f osg/docker-bake.hcl --load
docker run -it --rm htc-minimal-notebook:test-amd64 bash
```
