#!/bin/bash

# Run the scripts in /image-init.d/, and then the requested command.
# Derived images use these scripts for runtime customizations.
#
# Sourcing each script lets it set the requested command's environment.

shopt -s nullglob
for x in /image-init.d/*.sh; do source "$x"; done
shopt -u nullglob

exec "$@"
