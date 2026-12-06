#! /bin/bash
# Runs ansible-playbook against this repo's inventory, with the versions it pins.
set -e

ANSIBLE_VERSION=14.4.0
# a local .venv can make uv pick a python too old for this ansible
PYTHON_VERSION=3.14

cd "$( dirname -- "${BASH_SOURCE[0]}" )"

if ! command -v uv > /dev/null; then
  echo 'uv not found: https://docs.astral.sh/uv/getting-started/installation/'
  exit 1
fi

exec uv run --no-project --python "${PYTHON_VERSION}" --with "ansible==${ANSIBLE_VERSION}" \
  ansible-playbook -i inventory.yaml "$@"
