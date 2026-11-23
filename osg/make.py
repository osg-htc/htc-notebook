#!/usr/bin/env python3
"""Generate the build contexts in osg/notebooks/ for the OSG images.

Each image extends upstream's template. Its Dockerfile is
the concatenation of these files:

1. template/Dockerfile, with <BASE_IMAGE> replaced by a line
   from osg/BASE_IMAGES.txt;
2. osg/Dockerfile;
3. osg/rstudio/Dockerfile, for the datascience image only.

Its other files come from template/ and osg/files/.
"""

from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent.parent
OSG_DIR = ROOT / 'osg'
NOTEBOOKS_DIR = OSG_DIR / 'notebooks'
FILES_DIR = OSG_DIR / 'files'
TEMPLATE_DIR = ROOT / 'template'

# Docker Hub runs the scripts in hooks/. GitHub Actions builds
# the OSG images.
TEMPLATE_IGNORE = shutil.ignore_patterns('Dockerfile', 'hooks')

DF_TEMPLATE = (TEMPLATE_DIR / 'Dockerfile').read_text()
DF_OSG = (OSG_DIR / 'Dockerfile').read_text()
DF_RSTUDIO = (OSG_DIR / 'rstudio' / 'Dockerfile').read_text()


def relative_file_paths(root):
    """Return the paths of the files under root, relative to root."""
    return {p.relative_to(root) for p in root.rglob('*') if p.is_file()}


def check_for_collisions():
    """Fail if a file in osg/files/ would replace one from template/."""
    osg_files = relative_file_paths(FILES_DIR)
    template_files = relative_file_paths(TEMPLATE_DIR)
    collisions = sorted(str(p) for p in osg_files & template_files)
    if collisions:
        raise SystemExit(f'osg/files/ and template/ both contain: {", ".join(collisions)}')


def main():
    check_for_collisions()

    shutil.rmtree(NOTEBOOKS_DIR, ignore_errors=True)
    NOTEBOOKS_DIR.mkdir()

    (NOTEBOOKS_DIR / 'DO_NOT_MODIFY').write_text(
        'DO NOT MODIFY ANYTHING IN THIS DIRECTORY.\nRUN osg/make.py TO RECREATE ITS CONTENTS.\n'
    )

    for base_image in (OSG_DIR / 'BASE_IMAGES.txt').read_text().splitlines():
        if not base_image.strip():
            continue

        match = re.match(r'(.*)/(.*):(.*)', base_image)
        if not match:
            raise SystemExit(f'Not of the form repo/image:tag: {base_image}')

        image = match.group(2)
        image_dir = NOTEBOOKS_DIR / f'htc-{image}'

        shutil.copytree(TEMPLATE_DIR, image_dir, ignore=TEMPLATE_IGNORE)
        shutil.copytree(FILES_DIR, image_dir, dirs_exist_ok=True)

        parts = [DF_TEMPLATE.replace('<BASE_IMAGE>', base_image), DF_OSG]
        if image == 'datascience-notebook':
            parts.append(DF_RSTUDIO)
        (image_dir / 'Dockerfile').write_text('\n'.join(parts))


if __name__ == '__main__':
    main()
