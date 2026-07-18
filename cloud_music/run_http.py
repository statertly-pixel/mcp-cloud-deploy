#!/usr/bin/env python3
"""Cloud Music MCP — HTTP Server for mobile agents (Kelivo)"""
import sys, os
sys.path = [p for p in sys.path if "hermes-agent" not in p]
sys.path_importer_cache.clear()
BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(BASE, "src"))
sys.path.insert(0, os.getcwd())

# Import main module to get the mcp instance, but skip the __main__ block
import importlib.util, importlib.machinery
loader = importlib.machinery.SourceFileLoader("cloud_music_mcp.main",
    os.path.join(os.getcwd(), "cloud_music_mcp", "main.py"))
mod = loader.load_module()

print("Cloud Music MCP starting on :8931 (HTTP)...", flush=True)
mod.mcp.run(transport="http", host="0.0.0.0", port=8931)
