import hashlib
import importlib.metadata as m
import inspect
import pathlib
import platform
import shutil
import subprocess
from langgraph.graph import StateGraph
from langgraph.checkpoint.memory import MemorySaver

print("Python:", platform.python_version())
print("Node:", subprocess.check_output(["node", "--version"], text=True).strip())
for name in ("langgraph", "langgraph-checkpoint", "pytest", "pglast"):
    print(name, m.version(name))
for name in ("psql", "postgres", "initdb", "docker"):
    print(name, shutil.which(name))
print("StateGraph.compile", inspect.signature(StateGraph.compile))
print("MemorySaver:", MemorySaver)
print("StateGraph source:", inspect.getfile(StateGraph))
for name in ("../CONTRACTS.json", "../docs/STEP1_IMPLEMENTATION_BRIEF.md",
             "../docs/master-blueprint.extracted.txt"):
    print("SHA256", name, hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest())
