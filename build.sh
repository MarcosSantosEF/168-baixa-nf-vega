#!/bin/bash

zip -r "bot.zip" * -x "bot.zip" "*.venv/*" "venv/*" ".gitignore" "README.md" "__pycache__/*" "*.pyc" "release.py" "build.sh"