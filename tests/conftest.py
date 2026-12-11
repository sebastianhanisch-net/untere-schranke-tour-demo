"""Gemeinsame Fixtures: die Mini-Instanz (Handbeispiel, sieben Orte A bis G) und der Gegenfall mit sechs Orten."""

import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pytest  # noqa: E402

import ust_instanz as I  # noqa: E402


@pytest.fixture
def hand7():
    return I.karte("hand7", 7, 0)


@pytest.fixture
def hand6():
    return I.karte("hand6", 6, 0)
