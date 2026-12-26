"""Chạy MatchHub bằng một lệnh: python run.py  (mở http://localhost:8000)."""

import argparse
import os

import uvicorn

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = ap.parse_args()
    uvicorn.run("server.main:app", host=args.host, port=args.port)
