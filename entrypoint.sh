#!/bin/bash
set -e

if [ -f alembic.ini ]; then
    alembic upgrade head
fi

exec "$@"
