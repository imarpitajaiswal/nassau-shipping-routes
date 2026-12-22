"""Local audit only. python prepare.py /path/to/case.csv /path/to/public.zip"""

from routes import build, publish
import sys

if __name__ == "__main__":
    q = build(*sys.argv[1:])
    publish(q)
    print("Verified", len(q), "distinct IDs from", q.Lines.sum(), "product rows.")
