import os

def execute_task_b():
    return os.environ.get("ENV_VAR_B", "default")
