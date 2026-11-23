# ----------------------------------------------------------------------
# Upgrade R, install RStudio Server, and make RStudio Server available
# from Jupyter through jupyter-rsession-proxy.
#
# RStudio Server: https://posit.co/download/rstudio-server/
# jupyter-rsession-proxy: https://github.com/jupyterhub/jupyter-rsession-proxy
#
# Posit's list of installers names the "jammy" package for Ubuntu 22.04,
# Ubuntu 24.04, and Debian 13. The base images use Ubuntu 24.04.
# Source: https://www.rstudio.com/wp-content/downloads.json

ARG RSTUDIO_DEB=rstudio-server-2026.11.0-203-amd64.deb


## Upgrade R.
#
# Run mamba as the notebook user. The notebook user cannot modify files
# that root installs into the Conda environment.
#
# When a package has no build for the requested version of R, mamba
# removes the package instead of failing. Fail the build if the upgrade
# removes any package.
#
# Keep Python at or above its current version. Without that constraint,
# mamba downgrades Python from 3.13.7 to 3.13.2.
#
# Stay on R 4.5. As of 2026-11-23, conda-forge has no R 4.6 build
# of r-tidyverse.
USER $NB_UID:$NB_GID

RUN conda list | awk '!/^#/ { print $1 }' | sort > /tmp/packages-before \
    && mamba install --yes 'r-base~=4.5.3' "python>=$(python -V | cut -d ' ' -f 2)" \
    && conda list | awk '!/^#/ { print $1 }' | sort > /tmp/packages-after \
    && comm -23 /tmp/packages-before /tmp/packages-after > /tmp/packages-removed \
    && if [ -s /tmp/packages-removed ]; then cat /tmp/packages-removed; exit 1; fi \
    && rm /tmp/packages-before /tmp/packages-after /tmp/packages-removed \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}"


## Install RStudio Server. R is already in the Conda environment.
USER root

RUN cd /tmp \
    && wget https://download2.rstudio.org/server/jammy/amd64/${RSTUDIO_DEB} \
    && apt-get update -y \
    && apt-get install -y ./${RSTUDIO_DEB} \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* ./${RSTUDIO_DEB} \
    #
    # Configure `rserver`. Make each R session use
    # the Conda environment's R and prefer its shared libraries.
    #
    && mkdir -p /etc/rstudio \
    && printf '%s\n' \
          "rsession-which-r=$(command -v R)" \
          'rsession-ld-library-path=/opt/conda/lib/R/lib:/opt/conda/lib' \
          >> /etc/rstudio/rserver.conf \
    && true


## Install jupyter-rsession-proxy.
USER $NB_UID:$NB_GID

RUN python3 -m pip install --no-cache-dir jupyter-rsession-proxy \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}"
