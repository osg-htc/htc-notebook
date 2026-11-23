# Builds the OSG notebook images. Each image's build context is
# osg/notebooks/<image>/, which osg/make.py generates.
#
# The build.yml workflow sets the variables in this file, except TAG.
# Locally, run from the root of the repository:
#
#   IMAGES_TO_BUILD=htc-minimal-notebook docker buildx bake -f osg/docker-bake.hcl --load
#
# To build for another platform, also set PLATFORM.

# Comma-separated lists of the images to build and to push.
# IMAGES_TO_BUILD defaults to every image that osg/make.py generates.
# Update its default when osg/BASE_IMAGES.txt changes.
variable "IMAGES_TO_BUILD" {
  default = "htc-minimal-notebook,htc-datascience-notebook,htc-pytorch-notebook,htc-tensorflow-notebook"
}
variable "IMAGES_TO_PUSH" { default = "" }

# Where to push images, such as "hub.osg-htc.org/osg-jupyterhub".
variable "REGISTRY_REPO" { default = "" }

# The platform to build for.
variable "PLATFORM" { default = "linux/amd64" }

# The tag for the images that are not pushed. It gets the architecture
# as a suffix, such as "dev-amd64", so that a build for one architecture
# does not replace another's.
variable "TAG" { default = "dev" }

function "should_push" {
  params = [image]
  result = contains(split(",", IMAGES_TO_PUSH), image)
}

function "tags" {
  params = [image]
  result = [
    "${REGISTRY_REPO != "" ? "${REGISTRY_REPO}/" : ""}${image}:${TAG}-${split("/", PLATFORM)[1]}"
  ]
}

group "default" {
  targets = ["image"]
}

target "image" {
  name      = img
  matrix    = { img = split(",", IMAGES_TO_BUILD) }
  context   = "osg/notebooks/${img}"
  platforms = [PLATFORM]

  # Push only the images in IMAGES_TO_PUSH, by digest and without tags.
  # build.yml tags them when it combines the architectures' images
  # into one manifest. Leave the other images' output unset
  # so that --load still applies to them.
  tags   = should_push(img) ? ["${REGISTRY_REPO}/${img}"] : tags(img)
  output = should_push(img) ? ["type=registry,push-by-digest=true"] : []
}
