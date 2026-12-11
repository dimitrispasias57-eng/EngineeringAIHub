import sys

from .adapters.pipeline import Pipe, solve

if __name__ == "__main__":
    print(solve(Pipe.model_validate_json(sys.stdin.read())).model_dump_json())
