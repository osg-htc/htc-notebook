########################
# Dockerfile to make image spawned by CHTC Jupyterhub that
# launches a personal HTCondor instance upon spawning a
# notebook.  Designed to be used with SystemUserSpawner in mind.
# Author: Todd Tannenbaum <tannenba@cs.wisc.edu>
#
# Copyright (C) HTCondor Team, Computer Sciences Dept, Univ of Wisconsin-Madison
# Distributed under terms of the Apache Licence, Version 2.0.

FROM quay.io/jupyter/tensorflow-notebook:cuda-hub-5.3.0

# metadata
LABEL maintainer="chtc@cs.wisc.edu"

# select HTCondor release series (first two parts only!)
ARG REPO_VERSION=25.x

# default to jupyter lab
ENV JUPYTER_ENABLE_LAB=1

USER root

# add HTCondor config
COPY condor_config.local /etc/condor/condor_config.local

# add an entrypoint that starts HTCondor
COPY entrypoint.sh /.entrypoint.sh

# install HTCondor, and a few other convenience tools
# also fix permissions on the files copied above
RUN apt-get update -y \
 && apt-get install -y apt-transport-https apt-utils curl git gnupg less man vim \
 && mkdir -p /etc/apt/keyrings \
 && . /etc/os-release \
 && curl -fsSL "https://htcss-downloads.chtc.wisc.edu/repo/keys/HTCondor-${REPO_VERSION}-Key" -o /etc/apt/keyrings/htcondor.asc \
 && curl -fsSL "https://htcss-downloads.chtc.wisc.edu/repo/$ID/htcondor-${REPO_VERSION}-${VERSION_CODENAME}.list" -o /etc/apt/sources.list.d/htcondor.list \
 && apt-get update -y \
 && apt-get install -y condor \
 && apt-get clean -y \
 && rm -rf /var/lib/apt/lists/* \
 && condor_version \
 && chmod +x /.entrypoint.sh \
 && chown -R ${NB_UID}:${NB_GID} /home/${NB_USER}/.condor \
 && fix-permissions ${HOME}

USER $NB_UID:$NB_GID

# install HTCondor Python bindings, HTChirp
RUN pip install --no-cache-dir htcondor htchirp

ENTRYPOINT ["tini", "-g", "--", "/.entrypoint.sh"]
CMD ["start-notebook.sh"]

# ----------------------------------------------------------------------
# OSG additions to upstream's template.
#
# osg/make.py appends this file to template/Dockerfile.

USER root


## Add `sudo` configuration for running commands as `jovyan`.
COPY 90-run-as-jovyan /etc/sudoers.d/
RUN chmod 400 /etc/sudoers.d/*


## Install other tools.
#
# Upstream's template configures the HTCondor repository,
# which also provides Pelican.
RUN apt-get update -y \
    && apt-get install -y imagemagick pelican pelican-osdf-compat wget \
    && apt-get clean -y \
    && rm -rf /var/lib/apt/lists/* \
    #
    # Create the directory for scripts that run
    # when the container starts.
    #
    && mkdir /image-init.d/ \
    #
    # Remove the host name from the bash prompt.
    #
    && sed -i -e 's/@\\h//' /etc/bash.bashrc /home/jovyan/.bashrc \
    && true


## Make HTCondor's local credmon usable.
#
# /usr/sbin/condor_credmon_oauth runs the local credmon. It uses
# the system Python, not the Conda environment. When it cannot import
# `scitokens`, it creates no local credmon and reports no error.
#
# Ubuntu does not package `scitokens`, so install it from PyPI.
# Its dependencies come from Ubuntu. The `condor` package
# already requires python3-cryptography and python3-requests.
RUN apt-get update -y \
    && apt-get install -y --no-install-recommends python3-jwt python3-pip \
    && apt-get clean -y \
    && rm -rf /var/lib/apt/lists/* \
    && /usr/bin/python3 -m pip install \
          --no-cache-dir --break-system-packages --root-user-action=ignore \
          scitokens \
    #
    # Fail the build if the system Python cannot import
    # the local credmon as condor_credmon_oauth does.
    #
    && /usr/bin/python3 -c 'import sys, htcondor2; \
          sys.path.append(htcondor2.param.get("libexec", "/usr/libexec/condor")); \
          from credmon.CredentialMonitors.LocalCredmon import LocalCredmon' \
    && true


## Add an entrypoint that starts HTCondor and runs the scripts
## in /image-init.d/.
COPY osg-entrypoint.sh /entrypoint.sh
COPY run-image-init.sh /usr/local/bin/run-image-init.sh
RUN chmod 755 /entrypoint.sh /usr/local/bin/run-image-init.sh
ENTRYPOINT ["tini", "-g", "--", "/entrypoint.sh"]
CMD ["start-notebook.sh"]


# ----------------------------------------------------------------------
# Add support for sssd.
#
# Another container runs the sssd daemon and shares /var/lib/sss/pipes
# with the notebook container. The image does not configure sssd.
#
# To accommodate the shared directory, create the sssd user
# and group with fixed IDs. Otherwise, the sssd package would choose
# arbitrary IDs.

RUN groupadd -r -g 990 sssd \
    && useradd -r -g sssd -u 990 -d / -s /usr/sbin/nologin -c "System user for sssd" sssd \
    #
    && apt-get update \
    && apt-get install -y sssd \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*


# ----------------------------------------------------------------------
# Add support for Apptainer.
#
# Install Apptainer from its PPA. Unlike Apptainer's GitHub releases,
# the PPA provides packages for arm64. Launchpad's page for the PPA
# gives the fingerprint of its signing key.
#
# PPA: https://launchpad.net/~apptainer/+archive/ubuntu/ppa

ARG APPTAINER_PPA_FINGERPRINT=F6B0F5193D4F3301EF491FF0AFE36534FC6218AE

RUN curl -fsSL --create-dirs -o /etc/apt/keyrings/apptainer.asc \
          "https://keyserver.ubuntu.com/pks/lookup?op=get&options=mr&search=0x${APPTAINER_PPA_FINGERPRINT}" \
    && . /etc/os-release \
    && echo "deb [signed-by=/etc/apt/keyrings/apptainer.asc]" \
          "https://ppa.launchpadcontent.net/apptainer/ppa/ubuntu ${VERSION_CODENAME} main" \
          > /etc/apt/sources.list.d/apptainer.list \
    #
    && apt-get update \
    && apt-get install -y apptainer \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    #
    # Signal to Apptainer that it runs in an unprivileged container.
    # Reference: https://apptainer.org/docs/user/main/fakeroot.html
    #
    && rm -rf /etc/subuid /etc/subgid \
    #
    # Do not allow users to use Apptainer's setuid program flow.
    #
    && sed -i \
          -e 's/^allow setuid.*$/allow setuid = no/' \
          /etc/apptainer/apptainer.conf


# ----------------------------------------------------------------------
# Add tools, kernels, and extensions to the Jupyter environment.

ARG PIXI_VERSION=v0.84.2

RUN true \
    # Install Pixi. Its archive names use the architecture
    # that `uname -m` prints, such as "x86_64" or "aarch64".
    && (mkdir -p /tmp/pixi \
        && cd /tmp/pixi \
        && PIXI_ARCHIVE="pixi-$(uname -m)-unknown-linux-musl.tar.gz" \
        && curl -fsSL -O https://github.com/prefix-dev/pixi/releases/download/${PIXI_VERSION}/${PIXI_ARCHIVE} \
        && tar zxvf ${PIXI_ARCHIVE} \
        && cp pixi /usr/local/bin \
        && rm -rf /tmp/pixi) \
    # Show each kernel's Conda environment in the kernel's name.
    && printf '%s\n' \
          '' \
          '# Configure nb_conda_kernels.' \
          "c.CondaKernelSpecManager.name_format = '{display_name} (conda: {environment})'" \
          >> /etc/jupyter/jupyter_server_config.py \
    # && printf '%s\n' "c.CondaKernelSpecManager.env_filter = r'^(?!base)(.*)'" >>/etc/jupyter/jupyter_server_config.py \
    && true

USER $NB_UID:$NB_GID

RUN true \
    # Rename the "Python 3" kernel to "Python".
    && sed -i -e 's/Python 3/Python/' /opt/conda/share/jupyter/kernels/python3/kernel.json \
    # Allow notebooks to use kernels in Conda environments.
    && mamba install --yes nb_conda_kernels \
    # Install more kernels, JupyterLab extensions, and Python packages.
    # Upstream's template already installs the HTCondor Python bindings
    # and HTChirp.
    && python3 -m pip install -U --no-cache-dir \
          bash_kernel \
          jupyter_resource_usage \
          jupyterlab_git \
          jupyterlab_server_timer \
          pixi-kernel \
          git+https://github.com/brianaydemir/osgconnect-scripts.git@2to3 \
          'pelicanfs>=1.5.0' \
    && python3 -m bash_kernel.install --sys-prefix \
    && jupyter labextension disable "@jupyterlab/apputils-extension:announcements" \
    # Remove the package caches. Let the notebook user's group modify
    # the new files, as the Jupyter Docker Stacks images do.
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && true
