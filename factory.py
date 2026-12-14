#!/usr/bin/env python3
"""Entrada multiplataforma do TikTok Shop Factory: python factory.py <comando>  (ou ./factory, factory.cmd)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tsf.cli import main

if __name__ == "__main__":
    sys.exit(main())
