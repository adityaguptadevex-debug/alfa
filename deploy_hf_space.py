"""Deploy this project to a Hugging Face Docker Space."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create or update a Hugging Face Space from this folder."
    )
    parser.add_argument("--repo-id", required=True, help="Format: username/space-name")
    parser.add_argument("--token", required=True, help="Hugging Face user access token")
    parser.add_argument(
        "--space-sdk",
        default="docker",
        choices=["docker", "gradio", "streamlit", "static"],
        help="Space SDK type",
    )
    return parser.parse_args()


def main() -> int:
    try:
        from huggingface_hub import HfApi
    except ImportError:
        print(
            "Missing dependency: huggingface_hub. Install it with "
            "`python -m pip install huggingface_hub`.",
            file=sys.stderr,
        )
        return 1

    args = parse_args()
    api = HfApi(token=args.token)

    try:
        api.repo_info(repo_id=args.repo_id, repo_type="space")
    except Exception:
        api.create_repo(
            repo_id=args.repo_id,
            repo_type="space",
            space_sdk=args.space_sdk,
        )

    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="space",
        folder_path=str(ROOT),
        ignore_patterns=[
            ".venv/**",
            ".venv_verify/**",
            "__pycache__/**",
            "*.pyc",
            "*.log",
            "*.err.log",
            "*.out.log",
        ],
    )

    print(f"Deployed to https://huggingface.co/spaces/{args.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
