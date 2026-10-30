#!/usr/bin/env bash
# Downloads the corpus into data/raw. The Odoo docs (CC BY-SA 4.0) are not redistributed in this repo.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/raw

base=https://raw.githubusercontent.com/odoo/documentation/19.0/content
for f in administration/upgrade.rst \
  developer/reference/backend/{actions,data,http,mixins,module,orm,performance,reports,security,testing}.rst \
  developer/reference/upgrades/{upgrade_scripts,upgrade_utils}.rst; do
  curl -sSf "$base/$f" -o "data/raw/$(echo "$f" | tr '/' '_')"
done
curl -sSf https://raw.githubusercontent.com/Ssebv/odoo-19-migration-field-notes/main/README.md -o data/raw/field_notes.md
