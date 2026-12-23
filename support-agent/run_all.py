"""Run every task in order: python run_all.py"""
import subprocess, sys, shutil
from src.common import config

shutil.rmtree(config.TRACES, ignore_errors=True); config.TRACES.mkdir()
config.OUTPUTS.mkdir(exist_ok=True)
for module in ("src.task2_tools.run_live_actions", "src.task1_retrieval.run_retrieval",
               "src.task4_evaluation.eval_support", "src.task2_tools.run_live_actions",
               "src.task3_policy.run_redaction"):
    print(f"\n=== {module}", flush=True)
    subprocess.run([sys.executable, "-m", module], check=True)
with open(config.OUTPUTS / "test_output.txt", "w") as f:
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-v", "-p", "no:cacheprovider"],
                       stdout=f, stderr=subprocess.STDOUT)
print("\ntests exit code", r.returncode)
