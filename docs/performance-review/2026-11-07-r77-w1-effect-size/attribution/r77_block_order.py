#!/usr/bin/env python3
"""R77：生成 120 条 W1 腿的块内臂序（冻结用）。

20 个块 × 每块 6 腿，每块恰含 a/a/b/b/b0/b0 各两条；块内顺序由固定种子决定，
任何人可以用本脚本复算出与 r77-block-order.json 完全一致的结果。
"""
import json
import random

SEED = 20261106          # 冻结种子
BLOCKS = 20
ARMS = ["a", "a", "b", "b", "b0", "b0"]


def main():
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
    json.dump(blocks, open("r77-block-order.json", "w"), ensure_ascii=False, indent=2)
    seq = [l["arm"] for blk in blocks for l in blk["legs"]]
    print("legs=%d  a=%d b=%d b0=%d" % (len(seq), seq.count("a"), seq.count("b"), seq.count("b0")))


if __name__ == "__main__":
    main()
