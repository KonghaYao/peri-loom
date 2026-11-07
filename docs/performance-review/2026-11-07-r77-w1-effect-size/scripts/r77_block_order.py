#!/usr/bin/env python3
"""R77：生成 / 校验 120 条 W1 腿的块内臂序。

20 个块 × 每块 6 腿，每块恰含 a/a/b/b/b0/b0 各两条；块内顺序由固定种子决定。
任何人在任何机器上运行 `--check` 都必须得到与冻结文件逐字节一致的结果。

Usage:
  r77_block_order.py                 # 打印生成结果到 stdout（不写文件）
  r77_block_order.py --write <path>  # 写入 <path>
  r77_block_order.py --check <path>  # 复算并逐字节比较；不一致退出 1
"""
import argparse
import hashlib
import json
import random
import sys

SEED = 20261106          # 冻结种子
BLOCKS = 20
ARMS = ["a", "a", "b", "b", "b0", "b0"]


def build() -> list:
    rng = random.Random(SEED)
    blocks = []
    for b in range(1, BLOCKS + 1):
        arms = ARMS[:]
        rng.shuffle(arms)
        blocks.append({
            "block": "w1b%02d" % b,
            "legs": [{"leg": "w1b%02d-l%d" % (b, i + 1), "arm": arm, "order": i + 1}
                     for i, arm in enumerate(arms)],
        })
    return blocks


def serialise(blocks: list) -> bytes:
    # Byte-for-byte identical to the frozen attribution artifact:
    # json.dump(..., ensure_ascii=False, indent=2) with no trailing newline.
    return json.dumps(blocks, ensure_ascii=False, indent=2).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write")
    parser.add_argument("--check")
    args = parser.parse_args()

    body = serialise(build())
    digest = hashlib.sha256(body).hexdigest()
    seq = [leg["arm"] for block in build() for leg in block["legs"]]
    summary = "legs=%d a=%d b=%d b0=%d sha256=%s" % (
        len(seq), seq.count("a"), seq.count("b"), seq.count("b0"), digest)

    if args.check:
        actual = open(args.check, "rb").read()
        if actual != body:
            print("MISMATCH: %s" % args.check, file=sys.stderr)
            print("expected %s" % digest, file=sys.stderr)
            print("actual   %s" % hashlib.sha256(actual).hexdigest(), file=sys.stderr)
            return 1
        print("OK: %s" % summary)
        return 0
    if args.write:
        with open(args.write, "wb") as handle:
            handle.write(body)
        print("wrote %s (%s)" % (args.write, summary))
        return 0
    sys.stdout.write(body.decode("utf-8"))
    print("\n" + summary, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
