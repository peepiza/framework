"""Корневой conftest.py — обеспечивает импорт модулей проекта в тестах."""
import os
import sys

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret-key-not-for-production")

sys.path.insert(0, os.path.dirname(__file__))
