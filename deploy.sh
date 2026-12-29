#!/bin/bash

git fetch origin
git checkout -f origin/main

docker compose build --no-cache && docker compose up -d
