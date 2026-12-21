"""Explicit schema initialization or read-only connection check."""
import argparse

from . import setup

parser = argparse.ArgumentParser()
parser.add_argument("--initialize", action="store_true")
parser.add_argument("--enable-postgis", action="store_true")
args = parser.parse_args()
setup(args.initialize, args.enable_postgis)
